import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from production import quality_gate as gate


FILE_ID = "file-mocked"
DATA = b"pretend this is the exact candidate MP4"
BODY = {
    "verdict": "pass", "summary": "本样例的审片报告没有问题",
    "reviewed_intervals": [{"start_s": 0, "end_s": 4}],
    "checks": [{"category": c, "result": "pass", "start_s": 1, "end_s": 2, "evidence": "在 1–2 秒检查"}
               for c in gate.CATEGORIES],
    "findings": [],
}
EVIDENCE = [
    {"type": "video_read_call", "execution": "server", "status": "completed", "call_id": "call_1",
     "file_id": FILE_ID, "start_seconds": 0, "end_seconds": 4, "modalities": ["frames", "audio"]},
    {"type": "video_read_call_output", "execution": "server", "status": "completed", "call_id": "call_1",
     "output": {"frames": [{"timestamp_seconds": n/2} for n in range(8)], "audio": {"start_seconds": 0}}},
]


def response(body=None, evidence=None, model=gate.MODEL):
    out = copy.deepcopy(EVIDENCE if evidence is None else evidence)
    out.append({"type": "message", "role": "assistant",
                "content": [{"type": "output_text", "text": json.dumps(BODY if body is None else body)}]})
    return {"id": "resp_mocked", "status": "completed", "model": model, "output": out}


class QualityGateTest(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.video = Path(self.work.name) / "candidate.mp4"
        self.video.write_bytes(DATA)

    def mocked_review(self, res):
        def api(path, token, method, payload=None, content_type=None, timeout=180):
            self.assertEqual(token, "mock-key")
            if path == "files":
                self.assertEqual(method, "POST")
                self.assertIn(b"user_data", payload)
                self.assertIn(DATA, payload)
                return {"id": FILE_ID, "bytes": len(DATA)}
            if path == "responses":
                self.assertEqual(method, "POST")
                req = json.loads(payload)
                self.assertEqual(req["model"], gate.MODEL)
                self.assertFalse(req["store"])
                self.assertEqual(req["tools"], [{"type": "video_read", "execution": "server"}])
                self.assertEqual(req["input"][0]["content"][0]["file_id"], FILE_ID)
                self.assertTrue(req["text"]["format"]["strict"])
                return res
            if path == "files/" + FILE_ID:
                self.assertEqual(method, "DELETE")
                return {"deleted": True}
            self.fail(path)

        with patch.dict(os.environ, {"OPENAI_API_KEY": "mock-key"}), patch.object(gate, "_api", side_effect=api) as mocked:
            result = gate.review_video(self.video, True, duration_seconds=4)
        self.assertEqual(mocked.call_count, 3)
        return result

    def test_good_evidence_and_hash(self):
        result = self.mocked_review(response())
        self.assertEqual(result["sha256"], hashlib.sha256(DATA).hexdigest())
        self.assertEqual(result["status"], "passed")
        self.assertTrue(gate.verify_pass(result, self.video))
        self.video.write_bytes(DATA + b" changed")
        self.assertFalse(gate.verify_pass(result, self.video))

    def test_explicit_upload_and_key_required(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}), patch.object(gate, "_api") as mocked:
            for allowed in [False, True]:
                self.assertEqual(gate.review_video(self.video, allowed)["status"], "pending")
        mocked.assert_not_called()

    def test_wrong_model(self):
        self.assertEqual(self.mocked_review(response(model="gpt-6.2-astra"))["status"], "pending")

    def test_unreturned_output_and_diagnostic_fail_closed(self):
        missing = EVIDENCE[:1]
        diagnostic = copy.deepcopy(EVIDENCE)
        diagnostic[1]["output"] = "audio did not load"
        missing_audio = copy.deepcopy(EVIDENCE)
        del missing_audio[1]["output"]["audio"]
        no_binding = copy.deepcopy(EVIDENCE)
        del no_binding[0]["file_id"]
        partial = copy.deepcopy(EVIDENCE)
        partial[0]["end_seconds"] = 2
        partial[1]["output"]["frames"] = [{"timestamp_seconds": n/2} for n in range(4)]
        for evidence in [missing, diagnostic, missing_audio, no_binding, partial]:
            self.assertEqual(self.mocked_review(response(evidence=evidence))["status"], "pending")

    def test_blocker_cannot_pass_even_when_model_says_pass(self):
        body = copy.deepcopy(BODY)
        body["findings"] = [{"category": "hands_props", "severity": "blocker", "start_s": 2, "end_s": 2.2,
                             "observation": "手指穿进道具", "fix": "重设握持姿势再渲染"}]
        report = self.mocked_review(response(body=body))
        self.assertEqual(report["status"], "pending")
        self.assertEqual(report["verdict"], "retake")
        self.assertFalse(gate.verify_pass(report, self.video))


if __name__ == "__main__":
    unittest.main()
