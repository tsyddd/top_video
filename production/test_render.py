"""Small offline checks for the plan → composition contract."""
import json
from pathlib import Path
import tempfile
import unittest
import wave

import render


class ProductionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = json.loads((render.HERE / "sample.json").read_text(encoding="utf-8"))

    def plan(self):
        path = self.root / "plan.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        return render.load_plan(path)

    def test_selection_and_split(self):
        self.assertEqual([s["kind"] for s in self.plan()["scenes"]], ["rain","train","night","dawn"])
        self.assertEqual(len(render.pages("早" * 45)), 2)

    def test_bad_sum(self):
        self.data["duration_seconds"] -= 1
        with self.assertRaisesRegex(ValueError, "Sum"):
            self.plan()

    def test_nonfinite(self):
        for invalid in [True, float("nan"), -1, "4"]:
            self.data["scenes"][0]["duration_seconds"] = invalid
            with self.assertRaises(ValueError):
                self.plan()

    def test_text_is_not_executable(self):
        self.data["title"] = "</script><script>alert('bad')</script>"
        modules = self.root / "node_modules"
        gsap = modules / "gsap" / "dist"
        gsap.mkdir(parents=True)
        (gsap / "gsap.min.js").touch()
        self.data["scenes"] = self.data["scenes"][2:3]
        self.data["duration_seconds"] = 4
        project = self.root / "board"
        render.make_project(project, self.plan(), modules / ".bin" / "hyperframes")
        self.assertNotIn(self.data["title"], (project / "index.html").read_text(encoding="utf-8"))
        with wave.open(str(project / "score.wav"), "rb") as source:
            self.assertEqual(source.getnframes(), 4 * render.RATE)
            self.assertEqual(source.readframes(4 * render.RATE), bytes(8 * render.RATE))


if __name__ == "__main__":
    unittest.main()
