"""Source cards are evidence and editorial notes, not licensed copies of the works."""
from pathlib import Path
from urllib.parse import urlsplit
from .scene_music import check, required, worksheet, digest

KEYS=("title","author","version","source_url","rights_basis","usage")
BEAT=("goal","action","outcome","payoff")

def card(raw):
    required(raw,*KEYS)
    parsed=urlsplit(raw["source_url"])
    check(parsed.scheme=="https" and parsed.hostname, "底本需有原文或出处 HTTPS 链接")
    check(raw["usage"] in ("adaptation","reference-only"), "只读参考与改编底本必须分开")
    check(raw.get("checked") is True,"必须先核对版本、底本和改编权")
    if raw["usage"]=="adaptation":
        check(raw.get("external_credit_allowed") is True,"须允许片外文字署名")
        check(raw.get("in_video_credit_required",False) is False,"必须片内署名的版本不能用")
        host=parsed.hostname.lower().rstrip(".")
        check(not any(host==d or host.endswith("."+d) for d in ("bbc.co.uk","bbc.com","scriptslug.com")),
              "BBC、Script Slug 仅作为技法参考；改编需单独的授权依据")
    return {k:raw[k] for k in (*KEYS,"checked","external_credit_allowed","summary","technique") if k in raw}

def check_beats(plan,beats):
    template=worksheet(plan)
    check(type(beats) is list and len(beats)==len(template["scenes"]) and len(beats)>=2,
          "逐场提供目标、行动、结果和线索，数量须与分镜一致")
    seen=set()
    for beat in beats:
        check(isinstance(beat,dict),"场景记录需要对象")
        required(beat,*BEAT)
        pair=tuple("".join(beat[k].split()).lower() for k in ("action","outcome"))
        check(pair not in seen,"动作和结果重复，删掉无变化的场景")
        seen.add(pair)
    return template

def save_plan(lib,root,source,plan,beats,plan_path,write,model=None):
    check(source["usage"]=="adaptation","参考卡不得用作改编底本")
    template=check_beats(plan,beats)
    check(not any(sk in row.get("caption","") for row in plan["scenes"]
                  for sk in ("授权声明","署名：","许可协议","Creative Commons","CC BY","http://","https://")),
          "片内字幕不得写署名、许可或来源链接")
    path=root/"story.credits.txt"
    text=f'改编自《{source["title"]}》／{source["author"]}；版本：{source["version"]}。\n底本：{source["source_url"]}\n依据：{source["rights_basis"]}\n修改：重新编写为动画分镜、动作和对白。\n'
    check(not path.exists() or path.read_text(encoding="utf-8")==text,"已有其他版本的故事说明，请使用新工作目录")
    saved=lib.put("script",{"source_id":source["id"],"scene_beats":beats,"plan":plan,"provider":model or "local-intake"})
    report={"source":source,"script_id":saved["id"],"scene_beats":beats,
            "plan_sha":digest(plan_path),"model":model,
            "scope":"只检查字段、来源使用方式和场次；不能自动证明权属、情感或因果成立。"}
    write(root/"story-review.json",report)
    write(root/"sound-scenes.template.json",template)
    path.write_text(text,encoding="utf-8")
    return saved["id"]
