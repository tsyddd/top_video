import importlib.util
from pathlib import Path
import tempfile
import unittest
import wave

SPEC = importlib.util.spec_from_file_location("blender_render", Path(__file__).resolve().parents[1] / "production" / "blender_render.py")
blender_render = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(blender_render)


class BlenderHostTest(unittest.TestCase):
    def test_demo_audio_is_nonempty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.wav"
            blender_render.demo_audio(path, 1.12)
            with wave.open(str(path), "rb") as wav:
                self.assertEqual(wav.getframerate(), 44100)
                self.assertEqual(wav.getnframes(), 49392)
                data = wav.readframes(wav.getnframes())
                self.assertTrue(any(data))

    def test_rejects_unrecognized_engine(self):
        with self.assertRaises(ValueError):
            blender_render.render_blender(output=Path("a-new-output.mp4"), demo=True, engine="other")

    def test_requires_one_selected_source(self):
        with self.assertRaises(ValueError):
            blender_render.render_blender(output=Path("a-new-output.mp4"), demo=True, blend=Path("a.blend"))


if __name__ == "__main__":
    unittest.main()
