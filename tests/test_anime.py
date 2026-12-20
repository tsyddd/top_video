import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import anime


class AnimeTests(unittest.TestCase):
    def test_resume(self):
        buf = io.BytesIO()
        anime.Image.new("RGB", (16, 9)).save(buf, "PNG")
        doc = {"duration_seconds": 5, "scenes": [{"duration_seconds": 5, "visual": "rain"}]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(anime, "script", return_value=doc) as s, patch.object(anime, "frame", return_value=buf.getvalue()) as f:
            for count in (0, 1, 1):
                anime.run("rain", Path(tmp), count)
            s.assert_called_once()
            f.assert_called_once()
            with self.assertRaises(ValueError):
                anime.run("snow", Path(tmp), 1)

    def test_no_image(self):
        with patch.object(anime, "post", return_value={"output": []}):
            with self.assertRaises(ValueError):
                anime.frame({"scenes": [{"visual": "rain"}]}, 1)
