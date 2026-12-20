import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import workflow as w
from production.story_intake import card, check_beats


class StoryTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out=Path(d.name)
        self.examples=Path(w.__file__).parent/"examples"/"story"
        self.src=w.read(self.examples/"pear-source.json")
        self.plan=w.read(self.examples/"pear-plan.json")

    def run_stage(self,*args):
        w.story_stage(w.make_cli().parse_args([*args,"--workdir",str(self.out)]))

    def intake(self):
        sp=self.out/"source.json"
        w.write(sp,self.src)
        self.run_stage("story-intake","--source",str(sp))
        lib=w.Library(self.out/"story-library.sqlite")
        try: return lib.get("source")[0]["id"]
        finally: lib.close()

    def test_source_usage_and_external_credit(self):
        for override in (dict(source_url="https://www.scriptslug.com/story"),
                         dict(external_credit_allowed=False),dict(checked=False),dict(version="")):
            with self.assertRaises(ValueError): card({**self.src,**override})

    @patch("workflow.Astra")
    def test_reference_is_indexed_not_adapted(self,api):
        self.src["usage"]="reference-only"
        sid=self.intake()
        with self.assertRaises(ValueError):
            self.run_stage("adapt","--source-id",sid)
        api.assert_not_called()

    def test_avoid_repeated_beat_and_missing_consequence(self):
        beats=self.src["scenes"]
        with self.assertRaises(ValueError): check_beats(self.plan,[beats[0]]*4)
        beats[1]["outcome"]=""
        with self.assertRaises(ValueError): check_beats(self.plan,beats)

    def test_local_story(self):
        self.run_stage("story-intake","--source",str(self.examples/"pear-source.json"),
                       "--plan",str(self.examples/"pear-plan.json"))
        report=w.read(self.out/"story-review.json")
        self.assertIsNone(report["model"])
        self.assertIn(self.src["author"],(self.out/"story.credits.txt").read_text())
        self.assertEqual(len(w.read(self.out/"sound-scenes.template.json")["scenes"]),4)

    @patch("workflow.Astra")
    def test_mocked_adaptation(self,api):
        sid=self.intake()
        for row,beat in zip(self.plan["scenes"],self.src["scenes"]):
            row.update(beat)
        api.return_value.run.return_value=self.plan
        api.return_value.trace=[]
        self.run_stage("adapt","--source-id",sid,"--duration","90")
        self.assertEqual(w.read(self.out/"story-review.json")["model"],w.MODEL)
        self.assertEqual(api.return_value.run.call_args.args[0],"adapt")
        self.assertNotIn("goal",w.read(self.out/"production-plan.json")["scenes"][0])
