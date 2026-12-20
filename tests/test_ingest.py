from datetime import datetime, timezone
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from ingest import collect


NOW = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)


def row(url, stamp, **kw):
    return dict(kind="video", platform="bilibili", title="短片", url=url, published_at=stamp, **kw)


class TestIngest(unittest.TestCase):
    def test_import_boundaries_separate_kind_and_dedup(self):
        rows = [
            row("https://www.bilibili.com/video/BV123/?spm_id_from=X", "2026-12-07T20:00:00+08:00", views=5),
            row("https://m.bilibili.com/video/BV123", "2026-12-07T12:00:00Z", style_notes="旁白后留白"),
            row("https://www.bilibili.com/video/BV234", "2026-12-07T11:59:59Z"),
            row("https://www.bilibili.com/video/BV345", "2026-12-14T12:00:01Z"),
            row("https://www.bilibili.com/video/BV456", "2026-12-14T12:00:00"),
            {"kind": "trend", "platform": "news", "title": "热点", "url": "https://news.example/x", "published_at": "2026-12-14"},
        ]
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "in.json"
            p.write_text(json.dumps({"items": rows}), encoding="utf-8")
            result = collect(NOW, p, [])
        self.assertEqual(result["window"]["start"], "2026-12-07T12:00:00Z")
        self.assertEqual([x["kind"] for x in result["items"]], ["video", "trend"])
        self.assertEqual(result["items"][0]["style_notes"], "旁白后留白")
        self.assertEqual(result["items"][0]["views"], 5)
        self.assertEqual(result["duplicates_removed"], 1)
        self.assertEqual(result["sources"]["import"]["outside_window"], 2)
        self.assertEqual(result["sources"]["import"]["invalid"], 1)
        self.assertEqual(result["sources"]["bilibili"]["status"], "authorized_import")

    def test_youtube_default_no_key_no_network(self):
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": ""}), patch("ingest._read_url") as download:
            result = collect(NOW, None, ["AI 短片"])
        download.assert_not_called()
        self.assertEqual(result["sources"]["youtube"]["status"], "not_configured")

    def test_youtube_bounds_and_statistics(self):
        queries = []
        ids = ("dQw4w9WgXcQ", "abcdefghijk")

        def read(url):
            p = urlsplit(url)
            queries.append((p.path, parse_qs(p.query)))
            if p.path.endswith("/search"):
                items = [{"id": {"videoId": i}} for i in ids]
            else:
                # Reverse the response to assert search order is retained.
                items = [{"id": i, "snippet": {"title": i, "publishedAt": "2026-12-11T12:00:00Z"}, "statistics": {"viewCount": str(n)}}
                         for n, i in reversed(list(enumerate(ids, start=50)))]
            return json.dumps({"items": items}).encode()

        with patch.dict(os.environ, {"YOUTUBE_API_KEY": "mock-key"}), patch("ingest._read_url", side_effect=read):
            result = collect(NOW, None, ["AI short film", "AI short film"])
        self.assertEqual(len(queries), 2)
        self.assertEqual(queries[0][1]["publishedAfter"], ["2026-12-07T12:00:00Z"])
        self.assertEqual(queries[0][1]["publishedBefore"], ["2026-12-14T12:00:00Z"])
        self.assertEqual(queries[0][1]["order"], ["viewCount"])
        self.assertEqual(queries[1][1]["part"], ["snippet,statistics,contentDetails"])
        self.assertEqual([x["id"] for x in result["items"]], ["youtube:" + i for i in ids])
        self.assertEqual([x["views"] for x in result["items"]], [50, 51])

    def test_rss_bounds_and_type(self):
        feed = b"""<rss><channel><item><title>News</title><pubDate>Mon, 14 Dec 2026 11:00:00 +0000</pubDate>
        <link>https://example.com/news?utm_source=feed</link><description>Public news.</description></item>
        <item><title>missing-date</title><link>https://example.com/undated</link></item></channel></rss>"""
        with patch("ingest._read_url", return_value=feed):
            result = collect(NOW, None, [], ["https://example.com/feed"])
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["kind"], "trend")
        self.assertEqual(result["items"][0]["url"], "https://example.com/news")
        self.assertEqual(result["sources"]["rss"]["invalid"], 1)


if __name__ == "__main__":
    unittest.main()
