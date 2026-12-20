import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import workflow
from production import editorial_gate as gate


def story():
    beats = [
       dict(id="before",start=0,end=74,goal="load cart",action="handles cart",
            outcome="sees mark",cause=[],learns=["seller:mark"]),
       dict(id="turn",start=74,end=110,goal="identify wood",action="compares mark",
            outcome="makes choice",cause=["before"],knowledge_in=["seller:mark"]),
       dict(id="after",start=110,end=180,goal="return cart",action="speaks",
            outcome="corrects belief",cause=["turn"])]
    return dict(duration_seconds=180,beats=beats,initial_knowledge=[],
                payoffs=[dict(setup="before",payoff="after",clue="mark",reinterpretation="origin")],
                turn=dict(beat="turn",choice="speak",consequence="explains origin"))


def cue(start,end,role="score",offset=0):
    return dict(file="music.wav",start=start,end=end,role=role,offset=offset)


class EditorialGate(unittest.TestCase):
    def setUp(self):
        self.story=story()
        self.windows=[dict(beat=b["id"],start=b["start"],end=b["end"],kind="music",
                           reason="fixture") for b in self.story["beats"]]

    def coverage(self,cues,windows=None,length=200):
        runtime,beats=gate.story_beats(self.story)
        score,_=gate.music_evidence(dict(duration_seconds=runtime,windows=windows or self.windows,
                                         cues=cues),runtime,beats,probe=lambda _:length)
        return score

    def test_pears_36_of_180_has_two_large_holes(self):
        p=self.coverage([cue(74,110)])
        self.assertEqual(p["effective_music_seconds"],36)
        self.assertEqual([(r["start"],r["end"]) for r in p["uncovered"]],[(0,74),(110,180)])

    def test_crossfade_union_counts_once_and_diegetic_counts(self):
        p=self.coverage([cue(0,96),cue(88,180,"diegetic")])
        self.assertEqual(p["effective_music_seconds"],180)
        self.assertEqual(p["uncovered"],[])

    def test_source_early_end_and_foley_are_not_coverage(self):
        p=self.coverage([cue(0,180,offset=25)])
        self.assertEqual(p["uncovered"][-1]["start"],175)
        self.assertEqual(p["early_ending_sources"][0]["actual_end"],175)
        p=self.coverage([cue(0,180,"foley")])
        self.assertEqual(p["effective_music_seconds"],0)
        self.assertEqual(len(p["uncovered"]),3)

    def test_intentional_pause_requires_complete_plan(self):
        a,b,c=self.windows
        w=[a,dict(b,end=98),dict(b,start=98,end=100,kind="quiet",reason="hear the decision"),
           dict(b,start=100),c]
        p=self.coverage([cue(0,98),cue(100,180)],w)
        self.assertEqual(p["planned_quiet_seconds"],2)
        self.assertEqual(p["uncovered"],[])
        self.assertEqual(self.coverage([cue(0,180)],w)["quiet_conflicts"][0]["start"],98)
        with self.assertRaisesRegex(ValueError,"须无漏"):
            self.coverage([cue(0,180)],[a,dict(b,start=75),c])

    def test_future_knowledge_and_unpaid_clue_order_fail(self):
        self.story["beats"][1]["knowledge_in"]=["seller:future"]
        with self.assertRaisesRegex(ValueError,"先用后知"):
            gate.story_beats(self.story)
        self.story["beats"][1]["knowledge_in"]=["seller:mark"]
        self.story["payoffs"][0]["setup"]="after"
        with self.assertRaisesRegex(ValueError,"伏笔必须先于回收"):
            gate.story_beats(self.story)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_cli_stem_silence_must_fail_even_with_fully_located_music(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            tiny=story()
            for a,b in zip(tiny["beats"],[(0,4),(4,7),(7,10)]): a.update(start=b[0],end=b[1])
            tiny["duration_seconds"]=10
            workflow.write(d/"story.json",tiny)
            windows=[dict(beat=b["id"],start=b["start"],end=b["end"],kind="music",
                          reason="fixture") for b in tiny["beats"]]
            workflow.write(d/"music-plan.json",dict(duration_seconds=10,windows=windows,cues=[cue(0,10)]))
            for name,filt in [("music.wav",[]),("music-stem.wav",["-af","volume=enable='between(t,4,5)':volume=0"])]:
                subprocess.run(["ffmpeg","-v","error","-nostdin","-f","lavfi","-i","sine=frequency=420:duration=10",
                                *filt,str(d/name)],check=True)
            p=subprocess.run([sys.executable,str(workflow.__file__),"editorial-preflight","--story",str(d/"story.json"),
                              "--music-plan",str(d/"music-plan.json"),"--music-stem",str(d/"music-stem.wav"),
                              "--report",str(d/"editorial-report.json")],capture_output=True,text=True)
            self.assertEqual(p.returncode,3,p.stderr)
            observed=workflow.read(d/"editorial-report.json")
            self.assertEqual(observed["music"]["uncovered"],[])
            self.assertEqual(observed["status"],"blocked")
            self.assertGreaterEqual(observed["stem"]["unexpected_music_silence"][0]["end"],4.9)
            self.assertIs(observed["release_approved"],False)


if __name__=="__main__":
    unittest.main()
