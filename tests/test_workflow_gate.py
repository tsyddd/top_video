import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import workflow

class GateTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.candidate=self.root/"candidate.mp4"
        self.candidate.write_bytes(b"exact candidate")
        self.final=self.root/"final.mp4"
        self.report_path=self.root/"review.json"

    def run_gate(self,report, verify=None):
        with patch("workflow.read_duration",return_value=2), patch("production.quality_gate.review_video",return_value=report), patch("production.quality_gate.verify_pass",side_effect=verify):
            return workflow.review_candidate(self.candidate,self.report_path,output=self.final)

    def test_intersection_blocks_promotion_and_preserves_evidence(self):
        issue={"start":12,"end":14,"category":"mesh_intersection","detail":"boot passes through rail"}
        with self.assertRaises(workflow.PendingReview):
            self.run_gate({"status":"pending","verdict":"retake","findings":[issue]})
        self.assertFalse(self.final.exists())
        self.assertEqual(workflow.read(self.report_path)["findings"],[issue])
        self.assertTrue(self.candidate.exists())

    def test_existing_final_not_replaced_if_uncertain(self):
        self.final.write_bytes(b"previous approved")
        with self.assertRaises(workflow.PendingReview):
            self.run_gate({"status":"pending","verdict":"uncertain"})
        self.assertEqual(self.final.read_bytes(),b"previous approved")

    def test_exact_bytes_are_promoted_only_after_review(self):
        report={"status":"passed","verdict":"pass","sha256":hashlib.sha256(self.candidate.read_bytes()).hexdigest()}
        def verify(r,path):
            return hashlib.sha256(path.read_bytes()).hexdigest()==r["sha256"]
        self.run_gate(report,verify)
        self.assertEqual(self.final.read_bytes(),self.candidate.read_bytes())
        self.assertEqual(workflow.read(self.report_path),report)

    def test_stale_pass_rejected_and_report_downgraded(self):
        workflow.write(self.report_path,{"status":"passed","verdict":"pass"})
        with self.assertRaises(workflow.PendingReview):
            self.run_gate({"status":"passed","verdict":"pass"},lambda *args: False)
        self.assertFalse(self.final.exists())
        self.assertEqual(workflow.read(self.report_path)["verdict"],"uncertain")

    def test_draft_does_not_claim_complete(self):
        paths=[workflow.production_target(self.final, True) for _ in range(2)]
        self.assertTrue(all(".unreviewed-" in p.name for p in paths))
        self.assertNotEqual(*paths)

if __name__=="__main__":
    unittest.main()
