import json, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from production.bili_package import package
from production.scene_music import digest

class BiliPackageTest(unittest.TestCase):
    def test_export_no_overwrite_and_exact_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            video=root/"film.mp4"; video.write_bytes(b"fixture video")
            video.with_suffix(".credits.txt").write_text("music credits",encoding="utf-8")
            a=root/"a.jpg"; a.write_bytes(b"cover4")
            b=root/"b.jpg"; b.write_bytes(b"cover16")
            brief=root/"brief.json"; brief.write_text(json.dumps(dict(title="film",description="story",section="动画",tags=["故事"],local_qa="fixture",ai_generated=True,additional_credits=["original story"])),encoding="utf-8")
            out=root/"post.zip"
            def probe(p):
                w,h=(4,3) if p==a else (16,9)
                return {"streams":[{"codec_type":"video","codec_name":"mjpeg","width":w,"height":h}]}
            with patch("production.bili_package.release_check") as check, patch("production.bili_package.probe",side_effect=probe):
                package(video,a,b,brief,out)
                check.assert_called_once_with(video)
                with zipfile.ZipFile(out) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(z.read("video.mp4"),video.read_bytes())
                    self.assertIn(digest(video),z.read("video.sha256").decode())
                    self.assertIn("original story",z.read("post.txt").decode())
                with self.assertRaises(ValueError): package(video,a,b,brief,out)
                with self.assertRaises(ValueError): package(root/"a.draft.mp4",a,b,brief,root/"new.zip")
