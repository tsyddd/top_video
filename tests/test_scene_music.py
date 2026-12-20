import json
from pathlib import Path
import shutil
import tempfile
import unittest
import subprocess
import sys
import workflow
from production import scene_music as mod

class SceneMusicTest(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir=Path(td.name)
        self.plan=self.dir/"plan.json"
        self.marks=self.dir/"marks.json"
        self.root=self.dir/"session"
        self.dry=self.dir/"dry.mp4"
        self.final=self.dir/"candidate.mp4"
        self.scene={"visual":"an empty cart","audio":"cart wheel","duration_seconds":22}
        plan={"duration_seconds":22,"scenes":[self.scene]}
        workflow.write(self.plan,plan)
        marks=mod.worksheet(plan)
        marks["scenes"][0].update(emotion_change="curious to amused",priority_sound="wheel",intent="audition",cue_in=4,cue_out=13)
        workflow.write(self.marks,marks)

    def cli(self,*args,expected=0):
        p=subprocess.run([sys.executable,str(Path(workflow.__file__))]+[str(x) for x in args],
                         text=True,capture_output=True)
        self.assertEqual(p.returncode,expected,p.stderr)
        return p

    def setup_lock(self):
        self.cli("sound-lock","--session",self.root,"--plan",self.plan,"--marks",self.marks)

    def test_missing_annotation_fails(self):
        marks=workflow.read(self.marks)
        marks["scenes"][0]["priority_sound"]=""
        workflow.write(self.marks,marks)
        with self.assertRaises(ValueError): mod.lock(self.root,self.plan,self.marks)
        self.assertFalse(self.root.exists())

    def test_scene_and_source_tamper(self):
        self.setup_lock()
        p=self.root/"locked.json"
        initial=p.read_text()
        p.write_text(initial+" ")
        with self.assertRaisesRegex(ValueError,"锁已变"): mod.validate(self.root)
        p.write_text(initial)
        self.plan.write_text("{}")
        with self.assertRaisesRegex(ValueError,"剧本已变"): mod.validate(self.root)

    def test_license_required_and_in_picture_rejected(self):
        row={"file":"a.wav","source_url":"https://example.org/a","license_url":"https://example.org/rights",
             "artist":"test","title":"demo","changes":"edit","fit_to_action":"tap","rights_evidence":"fiction test",
             "published_recording":True,"bilibili":True,"youtube":True,"sync_and_edit":True,"external_credit_allowed":False}
        with self.assertRaisesRegex(ValueError,"external_credit_allowed"): mod.music_candidate(self.root,row,4)
        with self.assertRaisesRegex(ValueError,"片内署名"):
            mod.music_candidate(self.root,dict(row,external_credit_allowed=True,in_video_credit_required=True),4)
        row.update(external_credit_allowed=True,license_url="https://creativecommons.org/licenses/by-nd/4.0/")
        with self.assertRaisesRegex(ValueError,"ND"): mod.music_candidate(self.root,row,4)

    def test_cli_review_blocks_unprepared_video(self):
        self.dry.write_bytes(b"not prepped")
        self.cli("review","--video",self.dry,"--output",self.final,expected=3)
        self.assertFalse(self.final.exists())

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'ffmpeg required')
    def test_cli_real_audio_three_takes_review_and_metadata(self):
        self.setup_lock()
        def ff(*args):
            subprocess.run(["ffmpeg","-nostdin","-v","error",*args],check=True)
        ff("-f","lavfi","-i","color=c=green:s=160x90:r=10:d=22","-f","lavfi","-i","sine=frequency=190:duration=22",
           "-metadata","artist=must-not-leak","-metadata","comment=must-not-leak","-metadata:s:a","handler_name=must-not-leak",
           "-c:v","libx264","-threads","1","-c:a","aac",str(self.dry))
        t=workflow.read(self.root/"tracks.json")
        for k,hz in [('A',370),('B',511)]:
            ff('-f','lavfi','-i',f'sine=frequency={hz}:duration=13',str(self.root/(k+'.wav')))
            t['cues'][0][k].update(file=k+'.wav',title='fixture '+k,artist='test artist',source_url="https://example.org/"+k,
                 license_url="https://example.org/lic",rights_evidence="fixture only",fit_to_action='wood creak',changes='cut',
                 published_recording=True,bilibili=True,youtube=True,sync_and_edit=True,external_credit_allowed=True)
        workflow.write(self.root/"tracks.json",t)
        self.cli('sound-audition','--session',self.root,'--dry',self.dry)
        folder=self.root/'audition'
        for k in ('A','B','none'):
            f=folder/f'scene-1-{k}.mp4'
            self.assertAlmostEqual(float(mod.probe(f)['format']['duration']),20,places=1)
            self.assertNotIn('must-not-leak',json.dumps(mod.probe(f)))
        with self.assertRaisesRegex(ValueError,"听验"): mod.finalize(self.root,self.final)
        d=mod.read(folder/'decision.json')
        d['choices'][0].update(select='A',reason='fixture test only')
        workflow.write(folder/'decision.json',d)
        draft=self.dir/"test.draft.mp4"
        self.cli("sound-preview","--session",self.root,"--output",draft)
        self.assertTrue(draft.is_file())
        self.assertFalse(draft.with_suffix(".sound.json").exists())
        with self.assertRaises(ValueError): mod.release_check(draft)
        with self.assertRaisesRegex(ValueError,"听验"): mod.finalize(self.root,self.final)
        d.update(picture_credit_free=True,listened_to_same_picture=True)
        workflow.write(folder/'decision.json',d)
        stem=self.dir/"music-stem.wav"
        self.cli("sound-finalize","--session",self.root,"--output",self.final,"--music-stem",stem)
        from production import editorial_gate as editorial
        self.assertAlmostEqual(editorial.audio_duration(stem),22,places=1)
        sound=mod.read(self.final.with_suffix(".sound.json"))
        self.assertEqual(sound["music_stem_sha256"],mod.digest(stem))
        self.assertNotIn('must-not-leak',json.dumps(mod.probe(self.final)))
        self.assertIn("fixture A",mod.load(self.final.with_suffix(".credits.txt")))
        self.assertNotIn("fixture B",mod.load(self.final.with_suffix(".credits.txt")))
        self.assertIn('[4, 13]',mod.release_check(self.final))
        self.cli("review","--video",self.final,"--output",self.dir/"no-session.mp4",
                 "--legacy-sound-only",expected=3)
        workflow.write(self.dir/"story.json",{"duration_seconds":22,
            "beats":[{"id":"a","start":0,"end":13,"goal":"find cart","action":"follows creak",
                      "outcome":"finds cart","cause":[]},
                     {"id":"b","start":13,"end":22,"goal":"use cart","action":"rolls cart",
                      "outcome":"goes home","cause":["a"]}],
            "payoffs":[{"setup":"a","payoff":"b","clue":"creak","reinterpretation":"cart wheel"}],
            "turn":{"beat":"b","choice":"roll cart","consequence":"go home"}})
        workflow.write(self.dir/"music-plan.json",{"duration_seconds":22,
             "windows":[{"beat":"a","start":0,"end":4,"kind":"quiet","reason":"hear approach"},
                        {"beat":"a","start":4,"end":13,"kind":"music","reason":"colour discovery"},
                        {"beat":"b","start":13,"end":22,"kind":"quiet","reason":"hear departure"}],
             "cues":[{"file":"session/A.wav","start":4,"end":13,"offset":0,"role":"score","gain_db":0}]})
        self.cli("editorial-preflight","--story",self.dir/"story.json","--music-plan",self.dir/"music-plan.json",
                 "--music-stem",stem,"--report",self.dir/"editorial-report.json")
        self.cli("review","--video",self.final,"--output",self.dir/"no-listen.mp4",
                 "--editorial-session",self.dir,expected=3)
        listening={"method":"human_listening","entire_final_listened":True,"same_picture_ab_control_listened":True,
                   "notes":[{"time":4,"observation":"synthetic fixture, not real review"},
                            {"time":13,"observation":"synthetic fixture, not real review"}],
                   "video_sha256":mod.digest(self.final),"preflight_sha256":mod.digest(self.dir/"editorial-report.json")}
        workflow.write(self.dir/"listening.json",listening)
        self.assertIn("独立审片",editorial.verify_release(self.dir,self.final,sound))
        listening["video_sha256"]="stale"
        workflow.write(self.dir/"listening.json",listening)
        with self.assertRaisesRegex(ValueError,"同一份最终候选"):
            editorial.verify_release(self.dir,self.final,sound)

        self.final.with_suffix('.credits.txt').write_text('oops')
        with self.assertRaises(ValueError): mod.release_check(self.final)
        d['choices'][0].update(select='none',reason='test control')
        workflow.write(folder/'decision.json',d)
        output=self.dir/'dry-choice.mp4'
        mod.finalize(self.root,output)
        self.assertIn("未使用",mod.load(output.with_suffix(".credits.txt")))
        self.assertIn("[]",mod.release_check(output))
