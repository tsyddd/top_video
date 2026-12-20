"""Offline synthetic v4 demonstration, intentionally blocked before rendering."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import subprocess
import sys

WORKFLOW = Path(__file__).resolve().parents[2] / "workflow.py"


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("--workdir",type=Path,required=True)
    a=ap.parse_args()
    root=a.workdir.resolve()
    root.mkdir(parents=True,exist_ok=False)

    def put(name,value):
        p=root/name
        p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        return p

    def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

    def cli(*args,expected=0):
        code=subprocess.run([sys.executable,str(WORKFLOW),*map(str,args)],check=False).returncode
        if code!=expected:
            raise SystemExit(f"Unexpected fixture exit: {code}; expected {expected}.")

    note={"kind":"human","evidence":"SYNTHETIC CLI fixture only, not a real approval."}
    brief=put("brief.json",{"brief":"仅用于测试的合成故事，无真实制作/审批。"})
    topic=put("topic.json",{"brief_sha256":sha(brief),"choice":"找回丢失的茶匙",
                          "mode":"original","user_authorized":True,
                          "authorization_note":"仅合成测试字段，不是事实上的用户许可。"})
    script=put("story.json",{"topic_sha256":sha(topic),"provenance":note,
                   "script_library":{"entry_id":"fixture-one","library_revision":"fixture-v1","basis":"合成测试"},
                   "duration_seconds":4,"beats":[
                   {"id":"beat1","start":0,"end":2,"goal":"找茶匙","action":"看到桌下反光","outcome":"知道位置","cause":[]},
                   {"id":"beat2","start":2,"end":4,"goal":"捡起茶匙","action":"弯腰捡起","outcome":"重新搅拌茶","cause":["beat1"]}],
                   "turn":{"beat":"beat2","choice":"捡起茶匙","consequence":"可以搅拌茶"},
                   "payoffs":[{"setup":"beat1","payoff":"beat2","clue":"桌下反光","reinterpretation":"茶匙反光"}]})
    board=put("storyboard.json",{"script_sha256":sha(script),"visual_style":"fixture",
                   "style_selection":{"mode":"original","rationale":"大色块便于验证可见道具",
                                    "original_design_note":"合成演示，不导入原作品","provenance":note},
                   "shots":[{"id":"shot1","beat":"beat1","start_s":0,"end_s":2,
                             "camera":"固定","composition":"桌脚与反光同画幅","continuity":"给后续捡拾定位置",
                             "contacts":[],"no_contacts_reason":"未接触道具"},
                            {"id":"shot2","beat":"beat2","start_s":2,"end_s":4,
                             "camera":"切换近景","composition":"茶匙在画面左侧","continuity":"同一把茶匙",
                             "contacts":[{"id":"pick","time_s":3,"expected":"手握茶匙，茶匙随后离地"}]}]})
    run=root/"run"
    cli("pipeline-init","--run-dir",run,"--producer","synthetic-producer","--brief",brief)
    for stage,f in (("topic",topic),("script",script),("storyboard",board)):
        cli("pipeline-stage","--run-dir",run,"--stage",stage,"--artifact",f)
    cli("pipeline-status","--run-dir",run)
    cli("render","--run-dir",run,"--draft-only",expected=1)
    cli("review","--run-dir",run,"--video",root/"unavailable.mp4","--output",root/"FINAL.mp4",expected=3)
    assert not list(root.rglob("*.mp4"))
    print("Synthetic fixture correctly blocked before rendering and delivery; no API calls.")


if __name__=="__main__":
    main()
