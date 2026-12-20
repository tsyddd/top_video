import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import workflow

BASE=Path(workflow.__file__).parent
MOCK_SOURCE={"id":"bio-01","person":"测试人物","title":"测试访谈",
             "url":"https://example.org/primary","verified_facts":["仅测试资料，不是真实事实"]}
TREND={"id":"trend-01","kind":"trend","title":"测试趋势","url":"https://example.org/news"}
REF={"reference_id":"ref","external_authorized_reference":True,
     "observations":[{"time":"00:05","detail":"可核对的画面笔记"}]}

class EditorialModeTest(unittest.TestCase):
    def setup_files(self, path):
        collected=path/"collected.json"
        workflow.write(collected,{"items":[TREND]})
        workflow.write(path/"references.json", {"references":[REF]})
        workflow.write(path/"facts.json", {"sources":[MOCK_SOURCE]})

    def options(self,path,extra=()):
        return workflow.make_cli().parse_args(["build","--provider","astra","--collected",str(path/"collected.json"),
                                               "--workdir",str(path),"--db",str(path/"library.sqlite"),
                                               "--references",str(path/"references.json"),"--duration","18",*extra])

    def full(self, path, mode, cited_ids, marker=None, plan_marker=None):
        fixture=workflow.read(BASE/"examples/demo-editorial.json")
        idea={**fixture["ideation"]["ideas"][0],"evidence_ids":cited_ids}
        script=fixture["script"]
        if marker:
            script["scenes"][0]["visual"]+=" "+marker
        plan=copy.deepcopy(script)
        if plan_marker:
            plan["scenes"][0]["visual"]=plan_marker
        def stub(role,data,schema,media_id=None):
            if role=="ideation":
                self.assertEqual(data["story_mode"],mode)
                self.assertEqual(bool(data["story_sources"]),mode=="verified-person")
                return {"ideas":[idea]}
            if role in ("script","match","production_plan"):
                self.assertEqual(data["story_mode"],mode)
                self.assertEqual([x["id"] for x in data["sources"]],["bio-01"] if mode=="verified-person" else [])
            if role=="script": return script
            if role=="style": return next(iter(fixture["styles"].values()))
            if role=="match": return {"style_id":data["available_styles"][0]["id"],**fixture["match"]}
            if role=="production_plan": return plan
            raise AssertionError(role)
        args=self.options(path,["--story-mode",mode,"--story-sources",str(path/"facts.json")] if mode=="verified-person" else [])
        lib=workflow.Library(args.db)
        try:
            with patch("workflow.Astra") as mock:
                mock.return_value.trace=[]
                mock.return_value.run.side_effect=stub
                workflow.editorial(args,lib)
        finally:
            lib.close()
        return workflow.read(path/"editorial.json")

    def test_default_live_is_humanistic(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            self.setup_files(path)
            self.assertEqual(self.full(path,"humanistic",["trend-01"])["story_mode"],"humanistic")

    def test_verified_handles_no_weekly_trends_and_threads_sources(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            self.setup_files(path)
            workflow.write(path/"collected.json", {"items":[]})
            report=self.full(path,"verified-person",["bio-01"],"【依据:bio-01】")
            self.assertEqual(report["selected_idea"]["story_sources"],[MOCK_SOURCE])

    def test_weekly_headline_is_not_a_person_source(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            self.setup_files(path)
            with self.assertRaisesRegex(ValueError,"真人选题没有引用"):
                self.full(path,"verified-person",["trend-01"])

    def test_missing_or_dropped_script_citation_blocks(self):
        for initial in ("【依据:made-up】","【依据:bio-01】"):
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)
                self.setup_files(path)
                with self.assertRaisesRegex(ValueError,"缺少有效"):
                    self.full(path,"verified-person",["bio-01"],initial,"不带有效依据的分镜")

    def test_verified_mode_missing_sources_fails_before_api(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            self.setup_files(path)
            args=self.options(path,["--story-mode","verified-person"])
            lib=workflow.Library(args.db)
            try:
                with patch("workflow.Astra") as mock, self.assertRaisesRegex(ValueError,"--story-sources"):
                    workflow.editorial(args,lib)
                mock.assert_not_called()
            finally:
                lib.close()
