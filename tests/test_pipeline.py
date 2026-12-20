"""Synthetic, offline run fixtures. Never a real reviewer/model receipt."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import workflow
from production import editorial_gate as editorial
from production import pipeline as p
from production import scene_music as sound


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class PipelineTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.r=self.root/"run"
        self.session=self.root/"editorial"
        self.session.mkdir()
        self.brief=self.put("brief.json",{"brief":"SYNTHETIC regression fixture, not a production film"})
        self.topic=self.put("topic.json",{"brief_sha256":p.digest(self.brief),"choice":"accept the crate",
                                        "mode":"original","user_authorized":True,
                                        "authorization_note":"synthetic test"})
        self.provenance={"kind":"human","evidence":"Synthetic regression test (not a real approval)"}
        self.script=self.put("editorial/story.json",{"duration_seconds":4,"topic_sha256":p.digest(self.topic),
            "provenance":self.provenance,"script_library":{"entry_id":"fixture","library_revision":"1","basis":"synthetic"},
            "beats":[{"id":"b1","start":0,"end":2,"goal":"look","action":"find blue crate","outcome":"knows object",
                      "cause":[]},{"id":"b2","start":2,"end":4,"goal":"collect","action":"pull blue crate",
                                    "outcome":"rescues object","cause":["b1"]}],
            "turn":{"beat":"b2","choice":"pull crate","consequence":"crate freed"},
            "payoffs":[{"setup":"b1","payoff":"b2","clue":"handle","reinterpretation":"grip"}]})
        self.board=self.put("board.json",{"script_sha256":p.digest(self.script),"visual_style":"fixture",
             "style_selection":{"mode":"original","rationale":"fixture only","original_design_note":"fixture",
                                "provenance":self.provenance},
             "shots":[dict(id="s1",beat="b1",start_s=0,end_s=2,camera="static",
                           continuity="introduction",composition="crate enters edge",contacts=[],
                           no_contacts_reason="wide composition before touch"),
                      dict(id="s2",beat="b2",start_s=2,end_s=4,camera="static",
                           continuity="same crate and axis",composition="crate handle",
                           contacts=[dict(id="grip",time_s=2.5,radius_s=.2,expected="crate handle stays at x=.2",
                                          anchor=dict(object="blue crate handle",x=.2,y=.5,tolerance=.04))])]})
        self.concept=self.put("concept.json",dict(reviewer="supervisor",provenance=self.provenance,script_sha256=p.digest(self.script),
                            storyboard_sha256=p.digest(self.board),verdict="pass",causality="look then pull",
                            staging="axis stable",risk_coverage="grip is contact",issues=[]))
        self.plan=self.put("editorial/music-plan.json",{"duration_seconds":4,"storyboard_sha256":p.digest(self.board),
            "windows":[{"beat":"b1","start":0,"end":2,"kind":"music","reason":"fixture test coverage"},
                       {"beat":"b2","start":2,"end":4,"kind":"music","reason":"fixture test coverage"}],
            "cues":[{"role":"score","file":"track.wav","start":0,"end":4,"offset":0}]})
        self.pic=self.root/"picture.unreviewed-fixture.mp4"
        self.mix=self.root/"candidate.mp4"
        self.final=self.root/"FINAL.mp4"

    def put(self,name,obj):
        f=self.root/name
        f.write_text(json.dumps(obj),encoding="utf-8")
        return f

    def cli(self,*args,expected=0):
        env={k:v for k,v in os.environ.items() if k!="OPENAI_API_KEY"}
        o=subprocess.run([sys.executable,str(Path(workflow.__file__)),*map(str,args)],
                         capture_output=True,text=True,env=env,timeout=60)
        self.assertEqual(o.returncode,expected,o.stdout+"\n"+o.stderr)
        return o

    def ff(self,*args):
        q=subprocess.run(["ffmpeg","-nostdin","-v","error",*map(str,args)],
                         capture_output=True,text=True)
        self.assertEqual(q.returncode,0,q.stderr)

    def register(self,stage,f,*args,expected=0):
        return self.cli("pipeline-stage","--run-dir",self.r,"--stage",stage,"--artifact",f,*args,expected=expected)

    def initialize(self):
        self.cli("pipeline-init","--run-dir",self.r,"--producer","producer","--brief",self.brief)

    def media(self, color="green"):
        for f in (self.pic,self.mix):
            f.unlink(missing_ok=True)
        self.ff("-f","lavfi","-i",f"color={color}:s=160x90:r=10:d=4",
                "-f","lavfi","-i","sine=frequency=190:duration=4",
                "-c:v","libx264","-threads","1","-c:a","aac",self.pic)
        self.ff("-i",self.pic,"-map","0:v:0","-map","0:a:0","-c","copy",self.mix)

    def prepare_audio_fixture(self):
        track,stem=(self.session/n for n in ("track.wav","music-stem.wav"))
        self.ff("-f","lavfi","-i","sine=frequency=400:duration=6",track)
        self.ff("-i",track,"-t","4",stem)
        pre=editorial.preflight(self.script,self.plan,stem)
        self.assertEqual(pre["status"],"measured")
        self.put("editorial/editorial-report.json",pre)
        c=self.mix.with_suffix(".credits.txt"); c.write_text("Synthetic fixture only",encoding="utf-8")
        sound_record=dict(video_sha=p.digest(self.mix),credit_sha=p.digest(c),
                          music_stem_sha256=p.digest(stem),music_source_sha256=[p.digest(track)],
                          music_cues=pre["plan_cues"],cue_intervals=[[0,4]],
                          contract="editorial-v2")
        self.put("candidate.sound.json",sound_record)

    def stages_to_evidence(self):
        self.initialize()
        self.media()
        self.prepare_audio_fixture()
        for s,f in (("topic",self.topic),("script",self.script),("storyboard",self.board),
                    ("concept",self.concept),("spotting",self.plan),("picture",self.pic)):
            self.register(s,f)
        self.register("mix",self.mix,"--editorial-session",self.session)
        self.ev=self.root/"evidence"
        self.cli("visual-evidence","--run-dir",self.r,"--directory",self.ev)

    def visual_record(self, *, reviewer="other-agent", x=.21, skipped=False, problems=()):
        ev=self.ev/"visual-evidence.json"
        meta=p.get_json(ev)
        groups=[]
        for g in meta["groups"]:
            checks={k:dict(result="pass",observation="synthetic fixture observation",frame=g["frames"][0])
                    for k in p.LOCAL_GROUPS[g["kind"]]}
            groups.append({"id":g["id"],"inspected_frames":g["frames"],"checks":checks,
                           "inspected_native_frames":[f["frame"] for f in g["native_frames"]]})
            if "anchor" in g:
                groups[-1]["anchor_observed"]={"visible":True,"x":x,"y":.5,"frame":g["anchor"]["frame"]}
        if skipped: groups.pop()
        return dict(reviewer=reviewer,provenance=self.provenance,verdict="pass",groups=groups,issues=list(problems),
                    evidence_sha256=p.digest(ev),video_sha256=p.digest(self.mix),
                    storyboard_sha256=p.digest(self.board),picture_revision_id=meta["picture_revision_id"])

    def test_omitted_stages_and_raw_named_final_are_not_deliverable(self):
        self.initialize()
        self.register("storyboard",self.board,expected=1)
        self.cli("render","--run-dir",self.r,"--draft-only",expected=1)
        self.media()
        shutil.copyfile(self.mix,self.final)
        self.cli("pipeline-delivery","--run-dir",self.r,"--video",self.final,expected=1)
        self.cli("review","--run-dir",self.r,"--video",self.final,"--output",self.root/"approved.mp4",
                 "--editorial-session",self.session,"--allow-upload",expected=3)
        self.cli("bili-package","--run-dir",self.r,"--video",self.final,"--brief",self.brief,
                 "--cover-4x3",self.root/"a.jpg","--cover-16x9",self.root/"b.jpg",
                 "--output",self.root/"upload.zip",expected=3)
        self.assertFalse((self.root/"approved.mp4").exists())
        self.assertFalse((self.root/"upload.zip").exists())

    def test_real_decoded_evidence_and_visible_shift_blocker(self):
        self.stages_to_evidence()
        meta=p.get_json(self.ev/"visual-evidence.json")
        self.assertEqual(meta["frame_count"],40)
        contact=next(g for g in meta["groups"] if g["kind"]=="contact")
        self.assertGreaterEqual(len(contact["frames"]),5)
        from PIL import Image
        self.assertEqual(len(contact["native_frames"]),3)
        with Image.open(self.ev/contact["native_frames"][1]["file"]) as img:
            self.assertEqual(img.size,(160,90))
        self.assertTrue(any(g["kind"]=="cut" for g in meta["groups"]))
        def run(doc,expected,revise=False):
            result=self.put("visual-test.json",doc)
            return self.cli("visual-review","--run-dir",self.r,"--report",result,
                            *(["--revise"] if revise else []),expected=expected)
        run(self.visual_record(reviewer="PRODUCER"),1)
        run(self.visual_record(skipped=True),1)
        run(self.visual_record(x=.55),3)
        self.assertEqual(p.status(self.r)["stages"]["visual"],"retake")
        run(self.visual_record(),1,revise=True)
        self.cli("pipeline-delivery","--run-dir",self.r,"--video",self.mix,expected=1)
        # Can't erase a retake by generating a new strip or wrapping the same source.
        self.ev=self.root/"retry-evidence"
        self.cli("visual-evidence","--run-dir",self.r,"--directory",self.ev,"--revise")
        run(self.visual_record(),1)
        # Producer can stage genuinely changed raster and both old supervisor results are obsolete.
        self.media(color="blue")
        self.register("picture",self.pic,"--revise")
        self.assertEqual(p.status(self.r)["stages"]["mix"],"missing")
        self.assertNotIn("visual",p.load(self.r)["stages"])

    def test_valid_supervision_does_not_replace_listening_or_hosted_review(self):
        self.stages_to_evidence()
        vr=self.put("visual.json",self.visual_record())
        self.cli("visual-review","--run-dir",self.r,"--report",vr)
        self.assertEqual(p.status(self.r)["stages"]["visual"],"pass")
        self.assertEqual(p.status(self.r)["delivery"],"blocked")
        with open(self.mix,"ab") as f: f.write(b"x")
        self.assertEqual(p.status(self.r)["stages"]["mix"],"stale")
        with open(self.mix,"r+b") as f: f.truncate(self.mix.stat().st_size-1)
        o=self.cli("review","--run-dir",self.r,"--video",self.mix,"--output",self.final,
                   "--editorial-session",self.session,"--allow-upload",expected=3)
        self.assertIn("真实听验",o.stderr)
        self.assertFalse(self.final.exists())
        pre=self.session/"editorial-report.json"
        self.put("editorial/listening.json",dict(method="human_listening",entire_final_listened=True,
             same_picture_ab_control_listened=True,video_sha256=p.digest(self.mix),preflight_sha256=p.digest(pre),
             notes=[{"time":1,"observation":"SIMULATED fixture"},{"time":3,"observation":"SIMULATED fixture"}]))
        h=self.root/"hosted.json"
        o=self.cli("review","--run-dir",self.r,"--video",self.mix,"--output",self.final,
                   "--editorial-session",self.session,"--allow-upload","--report",h,expected=3)
        self.assertEqual(p.get_json(h)["status"],"pending")
        self.assertFalse(self.final.exists())
        self.assertEqual(p.status(self.r)["hosted_astra"],"pending")
        # Test the local promotion adapter with a stub verifier; no fake production proof.
        with patch("production.quality_gate.verify_pass",return_value=True):
            p.approve(self.r,self.mix,self.session,h,self.final)
            p.require_delivery(self.r,self.final)
        self.assertEqual(self.final.read_bytes(),self.mix.read_bytes())
        self.assertTrue(self.final.with_suffix(".credits.txt").is_file())
        self.register("picture",self.pic,"--revise")
        self.assertEqual(p.status(self.r)["delivery"],"blocked")

    def test_many_disjoint_frame_selections_are_decoded(self):
        wanted=list(range(0,1200,3))
        graph=self.root/"many-select.txt"
        graph.write_text("select='"+p.compress_indices(wanted)+"'")
        result=subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",
                              "color=c=green:s=16x16:r=20:d=60",
                              "-filter_script:v",str(graph),"-fps_mode","passthrough",
                              "-f","framehash","-"],check=True,capture_output=True,text=True)
        self.assertEqual(sum(bool(line) and not line.startswith("#") for line in result.stdout.splitlines()),len(wanted))

    def test_mix_cannot_change_approved_picture(self):
        self.stages_to_evidence()
        old=self.media
        original=self.pic.read_bytes()
        old(color="red")
        self.pic.write_bytes(original)
        self.put("candidate.sound.json",dict(video_sha=p.digest(self.mix)))
        o=self.register("mix",self.mix,"--editorial-session",self.session,"--revise",expected=1)
        self.assertIn("混音改动画面",o.stderr)


if __name__=="__main__":
    unittest.main()
