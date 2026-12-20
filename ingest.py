"""Bounded metadata collection. No HTML scraping, video downloading or ranking."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree

UTC = timezone.utc
YOUTUBE_BASE = "https://www.googleapis.com/youtube/v3/"
MAX_FEEDS = 12
MAX_QUERIES = 12
MAX_URL_BYTES = 2_000_000
MAX_IMPORT_BYTES = 8_000_000
VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
TRACKERS = {"fbclid", "gclid", "spm_id_from", "vd_source", "share_source", "share_medium"}


def _stamp(value: str | datetime) -> datetime:
    if isinstance(value, str):
        value = value.strip()
        if len(value) == 10 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return datetime.fromisoformat(value).replace(tzinfo=UTC)
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("需要 YYYY-MM-DD 或含明确时区的 ISO 时间")
    return value.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _evidence_url(value: str) -> str:
    p = urlsplit(value.strip())
    if p.scheme not in ("https", "http") or not p.hostname or p.username or p.password:
        raise ValueError("链接必须为不含凭据的 HTTP(S) URL")
    hostname = p.hostname.casefold()
    # Normalize common platform link variants for deduplication, without resolving short links.
    if hostname in ("youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"):
        segments = p.path.strip("/").split("/")
        video_id = ""
        if hostname == "youtu.be":
            video_id = segments[0]
        elif p.path == "/watch":
            video_id = parse_qs(p.query).get("v", [""])[0]
        elif len(segments) > 1 and segments[0] in ("shorts", "live", "embed"):
            video_id = segments[1]
        if VIDEO_ID.fullmatch(video_id):
            return "https://www.youtube.com/watch?v=" + video_id
    if hostname in ("bilibili.com", "www.bilibili.com", "m.bilibili.com"):
        match = re.fullmatch(r"/video/((?i:bv)[a-zA-Z0-9]+|(?i:av)\d+)/?", p.path)
        if match:
            video_key = match[1][:2].upper() + match[1][2:] if match[1][:2].casefold() == "bv" else match[1].lower()
            return "https://www.bilibili.com/video/" + video_key
    query = urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
                       if not k.casefold().startswith("utm_") and k.casefold() not in TRACKERS])
    return urlunsplit((p.scheme, p.netloc.lower(), p.path or "/", query, ""))


def _normalize(raw: dict, origin: str) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("条目必须是对象")
    kind = raw.get("kind")
    if kind not in ("trend", "video"):
        raise ValueError("kind 应为 trend 或 video")
    title = raw.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("缺少 title")
    platform = raw.get("platform")
    if not isinstance(platform, str) or not platform.strip():
        raise ValueError("缺少 platform")
    url = _evidence_url(raw["url"])
    stamp = _stamp(raw["published_at"])
    views = raw.get("views")
    if views is not None:
        if (not isinstance(views, (int, str)) or isinstance(views, bool)
                or isinstance(views, str) and not views.isdecimal()):
            raise ValueError("views 应为非负整数")
        views = int(views)
        if views < 0:
            raise ValueError("views 应为非负整数")
    original_id = raw.get("id")
    identifier = (original_id.strip() if isinstance(original_id, str) and original_id.strip()
                  else kind + "-" + hashlib.sha256(url.encode()).hexdigest()[:16])
    item = {"id": identifier, "kind": kind, "platform": platform.strip().lower(),
            "title": title.strip()[:400], "url": url, "published_at": _iso(stamp),
            "views": views, "origin": origin}
    if origin == "youtube_api" and views is not None:
        item["observed_at"] = _iso(datetime.now(UTC))
    if origin == "authorized_import" and raw.get("observed_at"):
        item["observed_at"] = _iso(_stamp(raw["observed_at"]))
    if isinstance(raw.get("published_at"), str) and len(raw["published_at"].strip()) == 10:
        item["date_precision"] = "day"
    for key in ("summary", "description", "style_notes", "duration"):
        if isinstance(raw.get(key), str) and raw[key].strip():
            item[key] = raw[key].strip()[:2000]
    if isinstance(raw.get("tags"), list):
        item["tags"] = [x[:64] for x in raw["tags"] if isinstance(x, str)][:20]
    return item


def _filter_rows(rows: list, origin: str, start: datetime, end: datetime, stats: dict) -> list[dict]:
    out = []
    stats.update(received=len(rows), invalid=0, outside_window=0)
    for raw in rows:
        try:
            item = _normalize(raw, origin)
            if not start <= _stamp(item["published_at"]) <= end:
                stats["outside_window"] += 1
            else:
                out.append(item)
        except (TypeError, ValueError, AttributeError, KeyError, OverflowError):
            stats["invalid"] += 1
    stats["accepted"] = len(out)
    return out


def _feed_url(value: str) -> str:
    p = urlsplit(value)
    host = (p.hostname or "").casefold().rstrip(".")
    if p.scheme != "https" or not host or p.username or p.password or "." not in host or host.endswith((".local", ".localhost", ".internal")):
        raise ValueError("RSS 需要公开 HTTPS 链接")
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None and not literal.is_global:
        raise ValueError("不允许本地 RSS 地址")
    return value


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _read_url(url: str) -> bytes:
    # No inherited cookies or platform credentials. Do not redirect a keyed request.
    request = Request(url, headers={"User-Agent": "WeeklyVideoWorkflow/1.0", "Accept": "*/*"})
    with build_opener(_NoRedirect()).open(request, timeout=8) as response:
        data = response.read(MAX_URL_BYTES + 1)
        if len(data) > MAX_URL_BYTES:
            raise ValueError("源响应超过大小上限")
        return data


def _youtube(endpoint: str, key: str, **params) -> dict:
    parsed = json.loads(_read_url(YOUTUBE_BASE + endpoint + "?" + urlencode({"key": key, **params})))
    if not isinstance(parsed, dict) or not isinstance(parsed.get("items"), list):
        raise ValueError("YouTube 返回结构不匹配")
    return parsed


def _youtube_rows(start: datetime, end: datetime, queries: list[str], stats: dict) -> list[dict]:
    if not queries:
        stats.update(status="not_requested", accepted=0)
        return []
    key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not key:
        stats.update(status="not_configured", accepted=0, reason="缺少 YOUTUBE_API_KEY")
        return []
    safe_queries = list(dict.fromkeys(q.strip()[:120] for q in queries if isinstance(q, str) and q.strip()))[:MAX_QUERIES]
    ids: dict[str, None] = {}
    errors = []
    for q in safe_queries:
        try:
            rows = _youtube("search", key, part="snippet", type="video", q=q, order="viewCount",
                            publishedAfter=_iso(start), publishedBefore=_iso(end), maxResults=20)["items"]
            for hit in rows:
                video_id = hit.get("id", {}).get("videoId") if isinstance(hit, dict) else None
                if isinstance(video_id, str) and VIDEO_ID.fullmatch(video_id):
                    ids[video_id] = None
        except (URLError, OSError, ValueError, TypeError, AttributeError) as exc:
            errors.append(_error(exc))
    rows = []
    distinct = list(ids)
    for offset in range(0, len(distinct), 50):
        try:
            details = _youtube("videos", key, part="snippet,statistics,contentDetails", id=",".join(distinct[offset:offset+50]))["items"]
            # videos.list is a lookup; keep search's first-seen order.
            by_id = {v["id"]: v for v in details if isinstance(v, dict) and isinstance(v.get("id"), str)}
            for video_id in distinct[offset:offset+50]:
                hit = by_id.get(video_id)
                if hit is None:
                    continue
                snippet = hit.get("snippet") or {}
                rows.append({"id": "youtube:" + video_id, "kind": "video", "platform": "youtube",
                             "title": snippet.get("title"), "description": snippet.get("description"),
                             "url": "https://www.youtube.com/watch?v=" + video_id,
                             "published_at": snippet.get("publishedAt"),
                             "views": (hit.get("statistics") or {}).get("viewCount"),
                             "duration": (hit.get("contentDetails") or {}).get("duration")})
        except (URLError, OSError, ValueError, TypeError, AttributeError) as exc:
            errors.append(_error(exc))
    stats.update(status=("partial" if rows else "error") if errors else "ok",
                 queries_attempted=len(safe_queries), unique_search_hits=len(ids), errors=errors)
    return rows


def _error(exc: Exception) -> str:
    # Never include the request URL, since it could embed API keys.
    return "HTTP " + str(exc.code) if isinstance(exc, HTTPError) else type(exc).__name__


def _rss_rows(feed: str) -> list[dict]:
    data = _read_url(_feed_url(feed))
    if re.search(br"<!\s*(?:DOCTYPE|ENTITY)", data, flags=re.I):
        raise ValueError("RSS 不接受 DTD 或自定义实体")
    root = ElementTree.fromstring(data)

    def local(node):
        return node.tag.split("}")[-1]

    def child(node, *names):
        return next((c for c in node if local(c) in names), None)

    def content(node):
        return "" if node is None else " ".join(node.itertext()).strip()

    rows = []
    for entry in [node for node in root.iter() if local(node) in ("item", "entry")][:80]:
        link = next((c for c in entry if local(c) == "link" and c.attrib.get("rel", "alternate") == "alternate"), None)
        date = content(child(entry, "pubDate", "published", "date"))
        timestamp = None
        if date:
            try:
                timestamp = _stamp(date)
            except ValueError:
                try:
                    timestamp = _stamp(parsedate_to_datetime(date))
                except (ValueError, TypeError, OverflowError):
                    pass
        if timestamp is not None:
            timestamp = _iso(timestamp)
        rows.append({"kind": "trend", "platform": "rss", "title": content(child(entry, "title")),
                     "url": (link.attrib.get("href") or content(link)) if link is not None else "",
                     "published_at": timestamp, "views": None,
                     "summary": content(child(entry, "description", "summary"))})
    return rows


def collect(as_of: datetime, input_path: Path | None, youtube_queries: list[str],
            rss_urls: list[str] | None = None) -> dict:
    """Return separate trend/video records and source diagnostics for [as_of-7d, as_of] UTC."""
    end = _stamp(as_of)
    start = end - timedelta(days=7)
    sources = {"import": {}, "youtube": {}, "rss": {}, "bilibili": {}}
    items: list[dict] = []
    if input_path is None:
        sources["import"].update(status="not_requested", accepted=0)
    else:
        path = Path(input_path)
        with path.open("rb") as stream:
            raw = stream.read(MAX_IMPORT_BYTES + 1)
        if len(raw) > MAX_IMPORT_BYTES:
            raise ValueError("授权导入文件超过 8 MB")
        imported = json.loads(raw)
        rows = imported.get("items") if isinstance(imported, dict) else imported
        if not isinstance(rows, list):
            raise ValueError("授权导入格式为数组或含 items 数组的对象")
        sources["import"].update(status="ok")
        items.extend(_filter_rows(rows, "authorized_import", start, end, sources["import"]))

    youtube = sources["youtube"]
    rows = _youtube_rows(start, end, youtube_queries, youtube)
    if youtube["status"] not in ("not_requested", "not_configured"):
        items.extend(_filter_rows(rows, "youtube_api", start, end, youtube))

    rss = sources["rss"]
    feeds = list(dict.fromkeys(str(u) for u in rss_urls or []))[:MAX_FEEDS]
    if not feeds:
        rss.update(status="not_requested", accepted=0)
    else:
        rows, errors = [], []
        for url in feeds:
            try:
                rows.extend(_rss_rows(url))
            except (URLError, OSError, ValueError, ElementTree.ParseError) as exc:
                errors.append(_error(exc))
        rss.update(status=("partial" if rows else "error") if errors else "ok",
                   feeds_attempted=len(feeds), errors=errors)
        items.extend(_filter_rows(rows, "rss", start, end, rss))

    # Imported observations retain priority; refresh only public view-count data from API.
    dedup: dict[tuple[str, str], dict] = {}
    collisions = set()
    for item in items:
        pair = (item["kind"], item["url"])
        if pair in dedup:
            existing = dedup[pair]
            if item["origin"] == "youtube_api" and item["views"] is not None:
                existing.update(views=item["views"], observed_at=item["observed_at"])
            for key in ("summary", "description", "style_notes", "duration", "tags"):
                if key in item and key not in existing:
                    existing[key] = item[key]
            continue
        if item["id"] in collisions:
            item["id"] = item["kind"] + "-" + hashlib.sha256(item["url"].encode()).hexdigest()[:16]
        collisions.add(item["id"])
        dedup[pair] = item
    result = list(dedup.values())
    bilibili_count = sum(it["platform"] in ("bilibili", "b站", "哔哩哔哩") for it in result)
    sources["bilibili"].update(status="authorized_import" if bilibili_count else "not_configured",
                               accepted=bilibili_count,
                               reason="只接受授权导出或人工整理的来源，不自动请求 B 站网页")
    return {"window": {"start": _iso(start), "end": _iso(end), "timezone": "UTC"},
            "items": result, "sources": sources, "duplicates_removed": len(items) - len(result)}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="采集最近七天的热点、视频公开元数据，不下载视频。")
    parser.add_argument("--as-of", help="截止时间，含时区的 ISO 字符串；默认当前 UTC")
    parser.add_argument("--input", type=Path, help="授权的热点/视频元数据 JSON")
    parser.add_argument("--youtube-query", action="append", default=[], help="YouTube 官方 API 搜索词，可多次用")
    parser.add_argument("--rss", action="append", default=[], help="你有权使用的公开 HTTPS 新闻 RSS，可多次用")
    args = parser.parse_args()
    try:
        result = collect(_stamp(args.as_of) if args.as_of else datetime.now(UTC), args.input,
                         args.youtube_query, args.rss)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
