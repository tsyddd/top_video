"""Durable, fail-closed workflow ledger. Local evidence is not a hosted review."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from uuid import uuid4

from .editorial_gate import digest, preflight, story_beats, verify_release
from .scene_music import release_check

SCHEMA = "video-workflow-run-v4"
ORDER = ("topic", "script", "storyboard", "concept", "spotting", "picture", "mix", "evidence", "visual", "approved")
LOCAL_GROUPS = {
    "shot": ("composition", "object_position", "text"),
    "cut": ("continuity", "camera", "object_position"),
    "contact": ("contact", "occlusion", "object_position"),
}
SCAFFOLD = "workflow-run.json"
EPS = .002


def need(test, why):
    if not test:
        raise ValueError(why)


def get_json(p):
    v = json.loads(Path(p).read_text(encoding="utf-8"))
    need(isinstance(v, dict), f"需要 JSON 对象：{p}")
    return v


def text(v, name):
    need(isinstance(v, str) and 0 < len(v.strip()) <= 5000, f"缺少或无效：{name}")
    return v.strip()


def ident(v, label):
    v = text(v, label)
    need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", v) is not None, f"{label} 需为稳定 ID")
    return v


def number(v, lo, hi, label):
    need(type(v) in (int, float) and math.isfinite(v) and lo <= v <= hi, f"{label} 不在允许范围")
    return v


def atomic_json(p, v, *, create=False):
    p = Path(p)
    if create:
        need(not p.exists() and not p.is_symlink(), f"不覆盖已存在记录：{p}")
    with tempfile.NamedTemporaryFile(prefix=".pipeline-", dir=p.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write((json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode())
    try:
        if create:
            os.link(tmp, p)
        else:
            os.replace(tmp, p)
    finally:
        tmp.unlink(missing_ok=True)


def clock():
    return datetime.now(timezone.utc).isoformat()


def fingerprint(root, p):
    p = Path(p).resolve(strict=True)
    need(p.is_file() and p.stat().st_size > 0, f"工件不存在或为空：{p}")
    return {"path": os.path.relpath(p, root.resolve()), "sha256": digest(p), "bytes": p.stat().st_size}


def resolve(root, record):
    p = (root / record["path"]).resolve()
    need(p.is_file() and p.stat().st_size == record["bytes"] and digest(p) == record["sha256"],
         f"工件已变或缺失，退回相关阶段登记新版本：{record['path']}")
    return p


def load(root):
    root = Path(root)
    v = get_json(root / SCAFFOLD)
    need(v.get("schema") == SCHEMA and isinstance(v.get("stages"), dict), "无有效的 v4 run")
    need(tuple(v["stages"]) == ORDER[:len(v["stages"])], "阶段顺序无效")
    return v


def init(root, producer, brief):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    b = fingerprint(root, brief)
    need(text(get_json(brief).get("brief"), "brief"), "需要项目简报")
    manifest = {"schema": SCHEMA, "run_id": uuid4().hex, "producer": ident(producer, "producer"),
                "created": clock(), "brief": b, "stages": {}, "history": []}
    atomic_json(root / SCAFFOLD, manifest, create=True)
    return manifest


def checked(root, last=None):
    manifest = load(root)
    resolve(root, manifest["brief"])
    for stage, row in manifest["stages"].items():
        for ref in row["artifacts"].values():
            resolve(root, ref)
        if stage == last:
            break
    if last:
        need(last in manifest["stages"], f"缺少阶段 {last}")
    return manifest


def files_at(root, run, stage):
    return {name: resolve(root, rec) for name, rec in run["stages"][stage]["artifacts"].items()}


def artifact(root, run, stage, name="main"):
    return files_at(root, run, stage)[name]


def issue_list(issues, duration):
    need(isinstance(issues, list), "issues 必须是数组")
    for i in issues:
        need(isinstance(i, dict) and i.get("severity") in ("note", "blocker", "uncertain"), "缺陷严重级无效")
        text(i.get("category"), "issue category")
        text(i.get("observation"), "issue observation")
        text(i.get("fix"), "issue fix")
        a = number(i.get("start_s"), 0, duration, "issue start_s")
        number(i.get("end_s"), a, duration, "issue end_s")
    return any(i["severity"] != "note" for i in issues)


def provenance(doc, where):
    need(isinstance(doc,dict),f"{where} 缺可核验的创作来源")
    kind=doc.get("kind")
    need(kind in ("astra_api","astra_attested","human"),f"{where} 只能记录 GPT-6.3 Astra 或事实上的人工操作")
    text(doc.get("evidence"),f"{where} 证据")
    if kind!="human":
        need(re.fullmatch(r"gpt-6\.3-astra(?:-\d{4}-\d{2}-\d{2})?",str(doc.get("model"))) is not None,
             f"{where} 不允许其他模型或未知模型")
        if kind=="astra_api":
            need(re.fullmatch(r"resp[-_][A-Za-z0-9_-]{1,256}",str(doc.get("response_id"))) is not None,
                 f"{where} 需要真实 Responses API ID")
    return kind


def storyboard(doc, story):
    duration, beats = story_beats(story)
    text(doc.get("visual_style"), "visual_style")
    style=doc.get("style_selection")
    need(isinstance(style,dict) and style.get("mode") in ("library","original"),"需记录明确的风格选择")
    text(style.get("rationale"),"风格与剧本的匹配理由")
    provenance(style.get("provenance"),"风格选择")
    if style["mode"]=="library":
        for k in ("style_id","library_revision"): text(style.get(k),f"style {k}")
        sources=style.get("sources")
        need(isinstance(sources,list) and sources,"风格库选择须提供来源与可借鉴原则")
        for source in sources:
            need(text(source.get("url"), "style URL").startswith("https://"),"风格资料须使用 HTTPS")
            text(source.get("observation"),"风格技法依据")
    else:
        text(style.get("original_design_note"),"原创风格依据（不伪造参考片）")
    shots = doc.get("shots")
    need(isinstance(shots, list) and 1 <= len(shots) <= 300, "需要 1–300 个逐镜头范围")
    cursor, ids, events, covered = 0, set(), set(), set()
    for s in shots:
        sid = ident(s.get("id"), "shot ID")
        need(sid not in ids, f"重复镜头 {sid}")
        ids.add(sid)
        a = number(s.get("start_s"), 0, duration, "shot start")
        b = number(s.get("end_s"), a, duration, "shot end")
        need(abs(a-cursor) <= EPS and b-a >= .04, "镜头必须连续、无遗漏且不短于 0.04 秒")
        bid = s.get("beat")
        need(bid in beats and a >= beats[bid][0]-EPS and b <= beats[bid][1]+EPS, "镜头和叙事节拍错位")
        covered.add(bid)
        text(s.get("camera"), "camera")
        text(s.get("continuity"), "continuity")
        text(s.get("composition"), "composition")
        contacts = s.get("contacts")
        need(isinstance(contacts, list) and len(contacts) <= 25, "每镜头需显式列 contacts")
        if not contacts:
            text(s.get("no_contacts_reason"), "no_contacts_reason")
        for e in contacts:
            eid = ident(e.get("id"), "contact ID")
            need(eid not in events, f"重复 contact {eid}")
            events.add(eid)
            number(e.get("time_s"), a, b, "contact time")
            text(e.get("expected"), "contact expected")
            number(e.get("radius_s", .20), .12, 2, "contact radius_s")
            if "anchor" in e:
                an = e["anchor"]
                text(an.get("object"), "anchor object")
                number(an.get("x"), 0, 1, "anchor x")
                number(an.get("y"), 0, 1, "anchor y")
                number(an.get("tolerance"), .001, .25, "anchor tolerance")
        cursor = b
    need(abs(cursor-duration) <= EPS and covered==set(beats), "未覆盖整部剧本")
    return duration, shots


def inspector(run, doc):
    reviewer = ident(doc.get("reviewer"), "reviewer")
    provenance(doc.get("provenance"),"监督审核")
    need(reviewer.casefold() != run["producer"].casefold(), "制作人与监督审核员不可为同一 ID")
    return reviewer


def can_start_picture(root):
    run = checked(root, "spotting")
    need(run["stages"]["concept"]["status"] == "pass", "未通过独立分镜预审")
    return run


def ready_for(root, stage, replace):
    run = load(root)
    at = ORDER.index(stage)
    expected = ORDER[:at]
    available = tuple(run["stages"])
    need(available[:at] == expected, "缺少前置阶段：" + ", ".join(x for x in expected if x not in available))
    need(stage not in run["stages"] or replace, f"{stage} 已有版本；确认返工须显式 --revise")
    checked(root, expected[-1] if expected else None) if expected else resolve(root, run["brief"])
    for prev in expected:
        need(run["stages"][prev]["status"] == "pass", f"{prev} 仍阻塞，须先修复复审")
    return run


def record(root, run, stage, artifacts, status, *, reviewer=None, raster_identity=None, findings=None):
    at = ORDER.index(stage)
    invalid = {k: v for k, v in run["stages"].items() if ORDER.index(k) >= at}
    if invalid:
        run["history"].append({"at": clock(), "replaced_from": stage, "stages": invalid})
    run["stages"] = {k: v for k, v in run["stages"].items() if ORDER.index(k) < at}
    item = {"id": uuid4().hex, "at": clock(), "status": status,
            "artifacts": {k: fingerprint(root,v) for k,v in artifacts.items()},
            "parents": {k:v["id"] for k,v in run["stages"].items()}}
    if reviewer:
        item["reviewer"] = reviewer
    if raster_identity:
        item["picture_frames_sha256"] = raster_identity
    if findings:
        item["computed_findings"] = findings
    run["stages"][stage] = item
    atomic_json(Path(root) / SCAFFOLD, run)
    return item


def media_probe(path):
    p = subprocess.run(["ffprobe","-v","error","-show_streams","-show_format",
                        "-of","json",str(path.resolve())],check=True,capture_output=True,text=True, timeout=30)
    return json.loads(p.stdout)


def check_video(path, duration, need_audio):
    need(path.suffix.lower()==".mp4", "候选必须是本地 MP4")
    streams = media_probe(path)["streams"]
    vids = [s for s in streams if s.get("codec_type")=="video"]
    auds = [s for s in streams if s.get("codec_type")=="audio"]
    need(len(vids)==1 and (not need_audio or len(auds)==1), "候选需一条视频轨；混音需恰好一条音轨")
    for s in vids + (auds if need_audio else []):
        need(abs(float(s["duration"])-duration) <= .12, "视频/音轨时长与分镜不一致")


def frameclock(path):
    p = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_frames",
                        "-show_entries","frame=best_effort_timestamp_time","-of","json",str(path.resolve())],
                       check=True, capture_output=True, text=True, timeout=120)
    times = [float(x["best_effort_timestamp_time"]) for x in json.loads(p.stdout)["frames"]]
    need(times and abs(times[0]) < .01 and all(a < b for a,b in zip(times,times[1:])),
         "不能验证单调的原生帧时间轴（需从 0 开始）")
    return times


def framehashes(path):
    """Raster equality via FFmpeg frame hashes, not equality of MP4 stream metadata."""
    p = subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(path.resolve()),
                        "-map","0:v:0","-an","-c:v","rawvideo","-threads","1","-f","framehash","-"],
                       check=True, capture_output=True, text=True, timeout=180)
    rows = [x.split(",")[-1].strip() for x in p.stdout.splitlines() if x and not x.startswith("#")]
    need(rows, "未能解码画面")
    return rows


def register(root, stage, path, *, revise=False, editorial_session=None):
    root, path = Path(root), Path(path)
    need(stage in ORDER[:7], "这里只登记 topic 至 mix")
    run = ready_for(root, stage, revise)
    refs = {"main": path}
    checker = None
    status = "pass"
    doc = get_json(path) if stage in ORDER[:5] else None
    if stage == "topic":
        need(doc.get("brief_sha256")==run["brief"]["sha256"], "选题未关联当前简报")
        text(doc.get("choice"), "choice")
        mode = doc.get("mode")
        need(mode in ("trend", "original", "adaptation"), "选题模式未知")
        if mode == "original":
            need(doc.get("user_authorized") is True and text(doc.get("authorization_note"), "authorization_note"),
                 "原创取题需要用户确认或授权自行拟题")
        else:
            sources = doc.get("sources")
            need(isinstance(sources,list) and sources, "趋势/改编选题需提供真实来源/底本")
            for s in sources:
                need(text(s.get("url"), "source URL").startswith("https://"), "来源需 HTTPS")
                text(s.get("role"),"source role")
            if mode == "adaptation": text(doc.get("rights_note"),"rights_note")
            if mode == "trend":
                from datetime import datetime
                at=datetime.fromisoformat(text(doc.get("observed_at"),"observed_at").replace("Z","+00:00"))
                need(at.tzinfo is not None,"热榜观察日期必须包含时区")
                text(doc.get("scope"),"scope")
                for source in sources:
                    text(source.get("observation"),"来源当时的可核验观察")
    elif stage == "script":
        need(doc.get("topic_sha256")==run["stages"]["topic"]["artifacts"]["main"]["sha256"], "剧本未关联当前选题")
        lib=doc.get("script_library")
        need(isinstance(lib,dict),"必须记录剧本库条目来源")
        for k in ("entry_id","library_revision","basis"): text(lib.get(k),f"script library {k}")
        provenance(doc.get("provenance"),"编剧")
        story_beats(doc)
    elif stage == "storyboard":
        script = artifact(root,run,"script")
        need(doc.get("script_sha256")==digest(script), "分镜未关联当前剧本")
        storyboard(doc,get_json(script))
    elif stage == "concept":
        checker = inspector(run,doc)
        script, board = (artifact(root,run,x) for x in ("script","storyboard"))
        need(doc.get("storyboard_sha256")==digest(board) and doc.get("script_sha256")==digest(script),
             "分镜预审未绑定当前剧本与分镜")
        need(doc.get("verdict") in ("pass","retake","uncertain"), "预审结论不明确")
        for k in ("causality","staging","risk_coverage"):
            text(doc.get(k),f"概念预审 {k}")
        duration,_ = story_beats(get_json(script))
        if issue_list(doc.get("issues"),duration) or doc["verdict"]!="pass":
            status = "blocked"
    elif stage == "spotting":
        script = artifact(root,run,"script")
        need(doc.get("storyboard_sha256")==run["stages"]["storyboard"]["artifacts"]["main"]["sha256"],"配乐清单未绑定当前分镜")
        rep = preflight(script,path)
        need(rep["status"]=="pending_stem", "配乐计划有缺口、截断、留白冲突或无效源")
        refs.update({f"source-{i:03d}": path.parent/rel for i,rel in enumerate(rep["source_sha256"],1)})
    elif stage == "picture":
        length,_ = story_beats(get_json(artifact(root,run,"script")))
        check_video(path,length,False)
    elif stage == "mix":
        need(editorial_session is not None, "mix 必须关联 editorial-session：同源音乐分轨和真实审听")
        session = Path(editorial_session)
        for name, source in (("story.json","script"),("music-plan.json","spotting")):
            need(digest(session/name)==digest(artifact(root,run,source)),f"{name} 不是当前批准版本")
        length,_ = story_beats(get_json(artifact(root,run,"script")))
        check_video(path,length,True)
        need(frameclock(path)==frameclock(artifact(root,run,"picture"))
             and framehashes(path)==framehashes(artifact(root,run,"picture")),
             "混音改动画面或镜头节拍：需要重登记 picture 后再混音")
        refs.update({"stem":session/"music-stem.wav","editorial-report":session/"editorial-report.json",
                     "story":session/"story.json","music-plan":session/"music-plan.json",
                     "sound-receipt":path.with_suffix(".sound.json"),"credits":path.with_suffix(".credits.txt")})
        release_check(path)
        report = preflight(refs["story"],refs["music-plan"],refs["stem"])
        need(report["status"]=="measured" and get_json(refs["editorial-report"])==json.loads(json.dumps(report)),
             "实际配乐缺口或分轨、源/报告版本不匹配")
        need(get_json(refs["sound-receipt"]).get("music_stem_sha256")==report["stem"]["sha256"],
             "分轨与音画候选不匹配")
    return record(root,run,stage,refs,status,reviewer=checker)


def review_groups(shots, times):
    from bisect import bisect_left, bisect_right
    groups = []
    last = len(times)-1
    def nearest(t):
        j = min(last,bisect_left(times,t))
        return j-1 if j and abs(times[j-1]-t)<=abs(times[j]-t) else j

    def dense(a,b,at):
        ids = list(range(bisect_left(times,a-EPS),bisect_right(times,b+EPS)))
        n = nearest(at)
        return sorted(set(ids+[max(0,n-1),n,min(last,n+1)]))

    for q,s in enumerate(shots):
        a,b,sid = s["start_s"],s["end_s"],s["id"]
        lo,hi = bisect_left(times,a-EPS),bisect_left(times,b-EPS)-1
        need(0 <= lo <= hi <= last, f"镜头 {sid} 没有可核实帧")
        samples = set([lo,hi,(lo+hi)//2])
        for j in range(1,math.ceil((b-a)/.5)):
            ix = nearest(a+j*.5)
            if lo <= ix <= hi: samples.add(ix)
        groups.append({"id":f"shot:{sid}","kind":"shot","shot":sid,"frames":sorted(samples),
                       "brief": f"{s['camera']}；{s['composition']}"})
        if q:
            groups.append({"id":f"cut:{sid}","kind":"cut","shot":sid,"frames":dense(a-.16,a+.16,a),
                           "brief":s["continuity"]})
        for e in s["contacts"]:
            t,r=e["time_s"],e.get("radius_s",.20)
            obj={"id":f"contact:{e['id']}","kind":"contact","shot":sid,"frames":dense(t-r,t+r,t),
                 "brief":e["expected"]}
            if "anchor" in e:
                obj["anchor"]={**e["anchor"],"frame":nearest(t)}
            groups.append(obj)
    return groups


def compress_indices(indexes):
    runs=[]
    for n in indexes:
        if runs and n==runs[-1][1]+1: runs[-1][1]=n
        else: runs.append([n,n])
    terms=[f"eq(n,{a})" if a==b else f"between(n,{a},{b})" for a,b in runs]
    # FFmpeg's parser has a term limit for long flat sums. A balanced
    # parenthesized tree keeps depth logarithmic for real long productions.
    need(terms,"没有可解码证据帧")
    while len(terms)>1:
        terms=[f"({terms[i]}+{terms[i+1]})" if i+1<len(terms) else terms[i]
               for i in range(0,len(terms),2)]
    return terms[0]


def evidence(root, directory, *, revise=False):
    """Decode exact candidate. Thumbnail sheets support visual inspection, not approval."""
    from PIL import Image, ImageDraw
    root, directory = Path(root), Path(directory)
    run = ready_for(root,"evidence",revise)
    video,board,script=(artifact(root,run,x) for x in ("mix","storyboard","script"))
    duration,shots=storyboard(get_json(board),get_json(script))
    times=frameclock(video)
    groups=review_groups(shots,times)
    indices=sorted({i for g in groups for i in g["frames"]})
    need(len(indices)<=12000,"证据过大；按片段分工审片")
    dims=next(s for s in media_probe(video)["streams"] if s.get("codec_type")=="video")
    for g in groups:
        if g["kind"] != "shot":
            middle=g.get("anchor",{}).get("frame",g["frames"][len(g["frames"])//2])
            # Keep pre/center/post at native resolution to inspect details
            # that thumbnails can hide. Continuous overview still has all frames.
            g["detail_frames"]=sorted({g["frames"][0],middle,g["frames"][-1]})
    detail=sorted({n for g in groups for n in g.get("detail_frames",[])})
    need(len(detail)*dims["width"]*dims["height"]<=450_000_000,
         "高分辨率细节证据过大；先分出可监督的短段，再审核最终合成")
    directory.mkdir(parents=True,exist_ok=False)
    refs={}
    with tempfile.TemporaryDirectory(dir=directory) as temp:
        temp=Path(temp)
        def extract(wanted,where,scale):
            # -filter_script avoids platform argv limits, keeping expressions local.
            where.mkdir()
            graph=where/"select.txt"
            graph.write_text("select='"+compress_indices(wanted)+"'"+scale,encoding="ascii")
            subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(video.resolve()),
                            "-map","0:v:0","-an","-filter_script:v",str(graph),"-fps_mode","passthrough",
                            "-threads","1","-start_number","0",str(where/"%06d.png")],
                           check=True,capture_output=True,text=True,timeout=300)
            need(len(list(where.glob("*.png")))==len(wanted),"解码帧数与时间轴证据不匹配")
            return {n:where/f"{i:06d}.png" for i,n in enumerate(wanted)}
        found=extract(indices,temp/"overview",",scale=384:216:force_original_aspect_ratio=decrease,"
                                         "pad=384:216:(ow-iw)/2:(oh-ih)/2")
        full=extract(detail,temp/"native","") if detail else {}
        detail_files={}
        for n,f in full.items():
            name=f"native-{n:06d}.png"
            out=directory/name
            shutil.copyfile(f,out)
            refs[name]=out
            detail_files[n]={"frame":n,"file":name,"sha256":digest(out)}
        for i,g in enumerate(groups,1):
            g["sheets"]=[]
            g["native_frames"]=[detail_files[n] for n in g.pop("detail_frames",[])]
            for part,start in enumerate(range(0,len(g["frames"]),20),1):
                nums=g["frames"][start:start+20]
                img=Image.new("RGB",(384*4,236*math.ceil(len(nums)/4)),(19,22,29))
                d=ImageDraw.Draw(img)
                for j,n in enumerate(nums):
                    x,y=(j%4)*384,(j//4)*236
                    with Image.open(found[n]) as thumb:
                        img.paste(thumb,(x,y))
                    d.text((x+7,y+219),f"{g['id']} | frame {n} | {times[n]:.4f}s",fill=(244,242,227))
                name=f"sheet-{i:03d}-{part:02d}.png"
                out=directory/name
                img.save(out)
                refs[name]=out
                g["sheets"].append({"file":name,"sha256":digest(out),"frames":nums})
    payload={"schema":"visual-evidence-v1","run_id":run["run_id"],"video_sha256":digest(video),
             "storyboard_sha256":digest(board),"picture_revision_id":run["stages"]["picture"]["id"],
             "mix_revision_id":run["stages"]["mix"]["id"],"duration_seconds":duration,
             "frame_count":len(times),"time_s":{str(n):times[n] for n in indices},
             "groups":groups,"approval":False}
    report=directory/"visual-evidence.json"
    atomic_json(report,payload,create=True)
    return record(root,run,"evidence",{"main":report,**refs},"pass")


def visual_review(root,path,*,revise=False):
    root,path=Path(root),Path(path)
    run=ready_for(root,"visual",revise)
    ev=artifact(root,run,"evidence")
    video=artifact(root,run,"mix")
    board=artifact(root,run,"storyboard")
    prior=run["stages"].get("visual")
    need(not prior or prior["status"]!="retake",
         "同一成片已有明确缺陷；必须返工并生成不同画面的新 picture/mix/evidence，不能改判放行")
    # An evidence-only revision cannot erase retake on the same picture.
    blocked_rasters={
        item["picture_frames_sha256"] for row in run["history"]
        if (item:=row["stages"].get("visual")) and item["status"]=="retake"
    }
    raster=picture_frames_sha256(video) if blocked_rasters else None
    need(raster not in blocked_rasters, "旧缺陷仍绑定同一画面，须返工并重新导出")
    doc,meta=get_json(path),get_json(ev)
    checker=inspector(run,doc)
    need(doc.get("evidence_sha256")==digest(ev) and doc.get("video_sha256")==digest(video) and
         doc.get("storyboard_sha256")==digest(board) and
         doc.get("picture_revision_id")==run["stages"]["picture"]["id"],
         "独立复审不属于此分镜、渲染和最终编码的成片")
    need(doc.get("verdict") in ("pass","retake","uncertain"), "无有效监督结论")
    answers=doc.get("groups")
    need(isinstance(answers,list) and len(answers)==len(meta["groups"]), "逐镜、切镜或关键接触检查不全")
    failed=issue_list(doc.get("issues"),meta["duration_seconds"])
    retake=any(i["severity"]=="blocker" for i in doc["issues"]) or doc["verdict"]=="retake"
    computed=[]
    for g,r in zip(meta["groups"],answers):
        need(r.get("id")==g["id"] and r.get("inspected_frames")==g["frames"],
             f"{g['id']}：须逐组记录已查看的实际帧编号")
        need(r.get("inspected_native_frames",[])==[f["frame"] for f in g["native_frames"]],
             f"{g['id']}：须审原分辨率的切镜/关键接触三帧；细节看不清则 uncertain")
        checks=r.get("checks")
        need(isinstance(checks,dict) and checks.keys()==set(LOCAL_GROUPS[g["kind"]]),f"{g['id']}：检查项不全")
        for name,ch in checks.items():
            value=ch.get("result")
            text(ch.get("observation"),f"{g['id']} {name} observation")
            need(ch.get("frame") in g["frames"] and value in ("pass","retake","uncertain"),
                 f"{g['id']} {name}：不允许猜测证据或空缺")
            if value!="pass": text(ch.get("fix"),f"{g['id']} {name} fix")
            failed|=value!="pass"
            retake|=value=="retake"
        if "anchor" in g:
            exp,obs=g["anchor"],r.get("anchor_observed")
            need(isinstance(obs,dict) and obs.get("frame")==exp["frame"],f"{g['id']}：须观察指定帧对象中心")
            if obs.get("visible") is not True:
                text(obs.get("reason"), "anchor visibility")
                failed=True
            else:
                x=number(obs.get("x"),0,1,"anchor actual x")
                y=number(obs.get("y"),0,1,"anchor actual y")
                mismatch=math.hypot(x-exp["x"],y-exp["y"])>exp["tolerance"]
                failed|=mismatch
                retake|=mismatch
                if mismatch:
                    computed.append({"severity":"blocker","category":"object_position","group":g["id"],
                        "time_s":meta["time_s"][str(exp["frame"])],"object":exp["object"],
                        "planned":[exp["x"],exp["y"]],"observed":[x,y],"tolerance":exp["tolerance"],
                        "fix":"复核对象的镜头锚点、坐标变换和遮挡；修复后输出另一版画面并重审"})
    status="retake" if retake else "blocked" if failed or doc["verdict"]!="pass" else "pass"
    return record(root,run,"visual",{"main":path},status,reviewer=checker,
                  raster_identity=(raster or picture_frames_sha256(video)) if retake else None,
                  findings=computed)


def picture_frames_sha256(video):
    import hashlib
    return hashlib.sha256("\n".join(framehashes(video)).encode()).hexdigest()


def approve_inputs(root,video,editorial_session):
    root,video,session=Path(root),Path(video),Path(editorial_session)
    run=checked(root,"visual")
    need(run["stages"]["visual"]["status"]=="pass","独立视觉监督尚未通过")
    mix=files_at(root,run,"mix")
    need(digest(video)==digest(mix["main"]),"本次成片与已逐镜审核的准确编码文件不一致")
    for k,name in (("stem","music-stem.wav"),("editorial-report","editorial-report.json"),
                   ("story","story.json"),("music-plan","music-plan.json")):
        need(digest(session/name)==digest(mix[k]),"实际音轨、分镜或预检版本已变，须重审")
    try:
        return run, verify_release(session,video,get_json(mix["sound-receipt"]))
    except (OSError,KeyError,TypeError,ValueError) as e:
        raise ValueError("真实听验/音乐验收未通过；不得正式导出: "+str(e)) from e


def exclusive_copy(src,dst):
    dst=Path(dst)
    need(not dst.exists() and not dst.is_symlink(),f"不覆盖现有文件：{dst}")
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix=".workflow-",dir=dst.parent,delete=False) as file:
        tmp=Path(file.name)
    try:
        shutil.copyfile(src,tmp)
        need(digest(src)==digest(tmp),"复制期间源文件变化")
        os.link(tmp,dst)
    finally:
        tmp.unlink(missing_ok=True)


def approve(root,video,editorial_session,hosted_report,output):
    """Used only by review after authorized real hosted review passed."""
    from .quality_gate import verify_pass
    root,output,video=Path(root),Path(output),Path(video)
    run,_=approve_inputs(root,video,editorial_session)
    need("approved" not in run["stages"],"本版本已放行；不能覆写")
    need(output.suffix.lower()==".mp4" and not re.search(r"draft|unreviewed",output.stem,re.I),
         "正式输出须为非草稿命名的 MP4")
    need(verify_pass(get_json(hosted_report),video),"没有本版本的服务端 Astra 音画审核通过记录")
    mix=files_at(root,run,"mix")
    targets=[(video,output),(mix["credits"],output.with_suffix(".credits.txt")),
             (mix["sound-receipt"],output.with_suffix(".sound.json"))]
    need(all(not p.exists() and not p.is_symlink() for _,p in targets),"不覆盖旧成片或凭据")
    made=[]
    try:
        for src,dst in targets:
            exclusive_copy(src,dst)
            made.append(dst)
        need(verify_pass(get_json(hosted_report),output),"成片复制后改动，须重审")
        record(root,run,"approved",
               {"main":output,"hosted-report":hosted_report,"listening":Path(editorial_session)/"listening.json",
                "credits":targets[1][1],"sound-receipt":targets[2][1]},"pass")
    except Exception:
        for p in made: p.unlink(missing_ok=True)
        raise


def require_delivery(root,video):
    from .quality_gate import verify_pass
    root,video=Path(root),Path(video)
    run=checked(root,"approved")
    files=files_at(root,run,"approved")
    need(all(s["status"]=="pass" for s in run["stages"].values()),"仍有未通过阶段")
    need(digest(video)==digest(files["main"]) and verify_pass(get_json(files["hosted-report"]),video),
         "未取得与此文件完全一致的正式放行")
    return run


def status(root):
    root=Path(root)
    run=load(root)
    result={}
    first_missing=False
    for stage in ORDER:
        row=run["stages"].get(stage)
        if first_missing: result[stage]="waiting"
        elif not row:
            result[stage]="missing"
            first_missing=True
        else:
            try:
                files_at(root,run,stage)
                result[stage]=row["status"]
            except (ValueError,OSError,KeyError):
                result[stage]="stale"
            first_missing=result[stage]!="pass"
    try: resolve(root,run["brief"])
    except (OSError,ValueError,KeyError):
        return {"run_id":run["run_id"],"brief":"stale","stages":result,"delivery":"blocked",
                "actual_listening":"pending","hosted_astra":"pending"}
    ready=result["approved"]=="pass"
    return {"run_id":run["run_id"],"stages":result,
            "repair_revisions":len(run["history"]),"delivery":"approved" if ready else "blocked",
            "actual_listening":"verified" if ready else "pending",
            "hosted_astra":"verified" if ready else "pending"}


def draft_preview(root,video,output,user_request_note):
    """Explicit offline copy for draft review only; no authorization to send/publicize."""
    root,video,output=Path(root),Path(video),Path(output)
    text(user_request_note,"明确请求草稿的用户确认记录")
    need(output.name.lower().endswith(".draft.mp4"),"仅能导出明确 .draft.mp4 的私看草稿")
    run=checked(root,"picture")
    stage="mix" if "mix" in run["stages"] else "picture"
    need(digest(video)==digest(artifact(root,run,stage)),"待看草稿不属于此流程版本")
    notice=output.with_suffix(".review-needed.json")
    need(not notice.exists() and not notice.is_symlink(),"不覆盖草稿凭据")
    exclusive_copy(video,output)
    try:
        atomic_json(notice,{"draft":True,"private_review_only":True,"release_approved":False,
                            "run_id":run["run_id"],"request_note":user_request_note,
                            "video_sha256":digest(output)},create=True)
    except Exception:
        output.unlink(missing_ok=True)
        raise


def add_cli(sub):
    p=sub.add_parser("pipeline-init",help="开立制作运行记录；每部新视频一个目录")
    p.add_argument("--producer",required=True)
    p.add_argument("--brief",type=Path,required=True)
    p2=sub.add_parser("pipeline-stage",help="登记真实工件；返工显式废止所有下游批准")
    p2.add_argument("--stage",choices=ORDER[:7],required=True)
    p2.add_argument("--artifact",type=Path,required=True)
    p2.add_argument("--editorial-session",type=Path)
    e=sub.add_parser("visual-evidence",help="从同一最终编码 MP4 解码逐镜与连续帧证据，不会自动验收")
    e.add_argument("--directory",type=Path,required=True)
    v=sub.add_parser("visual-review",help="提交独立监督复审记录；缺帧、不确定和移位均阻塞")
    v.add_argument("--report",type=Path,required=True)
    st=sub.add_parser("pipeline-status",help="显示当前待审/完成阶段与可交付状态")
    dl=sub.add_parser("pipeline-delivery",help="核验正式可交付文件，不上传或发布")
    dl.add_argument("--video",type=Path,required=True)
    d=sub.add_parser("pipeline-draft-preview",help="用户明确要求私看片时生成有标签草稿；不是成片")
    d.add_argument("--video",type=Path,required=True)
    d.add_argument("--output",type=Path,required=True)
    d.add_argument("--user-request-note",required=True)
    for parser in (p,p2,e,v,st,dl,d):
        parser.add_argument("--run-dir",type=Path,required=True)
    for parser in (p2,e,v):
        parser.add_argument("--revise",action="store_true")


COMMANDS={"pipeline-init","pipeline-stage","visual-evidence","visual-review",
          "pipeline-status","pipeline-delivery","pipeline-draft-preview"}


def cli(a):
    if a.cmd=="pipeline-init": result=init(a.run_dir,a.producer,a.brief)
    elif a.cmd=="pipeline-stage": result=register(a.run_dir,a.stage,a.artifact,revise=a.revise,editorial_session=a.editorial_session)
    elif a.cmd=="visual-evidence": result=evidence(a.run_dir,a.directory,revise=a.revise)
    elif a.cmd=="visual-review": result=visual_review(a.run_dir,a.report,revise=a.revise)
    elif a.cmd=="pipeline-status": result=status(a.run_dir)
    elif a.cmd=="pipeline-delivery":
        require_delivery(a.run_dir,a.video)
        result={"delivery":"approved","video":str(a.video)}
    elif a.cmd=="pipeline-draft-preview":
        draft_preview(a.run_dir,a.video,a.output,a.user_request_note)
        result={"delivery":"private_draft_only","video":str(a.output),"release_approved":False}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 3 if result.get("status") in ("blocked","retake") else 0
