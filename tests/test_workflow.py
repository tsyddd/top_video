import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import workflow

ROOT=Path(workflow.__file__).parent

class WorkflowTest(unittest.TestCase):
    def test_demo_entry_and_library(self):
        with tempfile.TemporaryDirectory() as t:
            a=subprocess.run([sys.executable,str(ROOT/"workflow.py"),"demo","--workdir",t],check=True,capture_output=True)
            report=workflow.read(Path(t)/"editorial.json")
            self.assertEqual(report["provider"],"demo")
            self.assertEqual(len(report["ideas"]),3)
            self.assertEqual(len(report["styles"]),2)
            self.assertEqual(report["match"]["style_id"],report["selected_style"]["id"])
            self.assertEqual(sum(s["duration_seconds"] for s in report["script"]["scenes"]),18)
            db=workflow.Library(Path(t)/"demo-library.sqlite")
            try:
                self.assertEqual(len(db.get("idea")),3)
                self.assertEqual(len(db.get("script")),1)
                self.assertEqual(len(db.get("style")),2)
            finally:
                db.close()

    def test_same_payload_not_duplicated(self):
        with tempfile.TemporaryDirectory() as t:
            db=workflow.Library(Path(t)/"test.db")
            try:
                a=db.put("idea",{"b":2,"a":1})
                self.assertEqual(a,db.put("idea",{"a":1,"b":2}))
                self.assertEqual(len(db.get("idea")),1)
            finally:
                db.close()

    def test_bad_duration_and_bool_rejected(self):
        sample=workflow.read(ROOT/"examples/demo-editorial.json")["script"]
        with self.assertRaisesRegex(ValueError,"时长"): workflow.validate_script(sample,19)
        sample["scenes"][0]["duration_seconds"]=True
        with self.assertRaisesRegex(ValueError,"整数"): workflow.validate_script(sample,18)

    def test_api_payload_video_opt_in(self):
        from unittest.mock import Mock,patch
        response=Mock()
        response.__enter__=Mock(return_value=response)
        response.__exit__=Mock(return_value=False)
        response.read=Mock(return_value=json.dumps({"status":"completed","model":"gpt-6.3-astra","id":"resp-test","output":[{"type":"message","content":[{"type":"output_text","text":'{"ok":true}'}]}]}).encode())
        with patch.dict("os.environ",{"OPENAI_API_KEY":"test-only"}), patch("workflow.urlopen",return_value=response) as wire:
            agent=workflow.Astra()
            self.assertEqual(agent.run("style",{},workflow.STYLE,media_id="file-test"),{"ok":True})
            request=wire.call_args.args[0]
            body=json.loads(request.data)
            self.assertEqual(body["model"],"gpt-6.3-astra")
            self.assertEqual(body["tools"],[{"type":"video_read","execution":"server"}])
            self.assertFalse(body["store"])
            self.assertTrue(body["text"]["format"]["strict"])
            self.assertEqual(agent.trace[0]["response_id"],"resp-test")
            response.read.return_value=b'{"status":"completed","model":"other"}'
            with self.assertRaisesRegex(ValueError,"不降级"):
                agent.run("style",{},workflow.STYLE)

if __name__=="__main__":
    unittest.main()
