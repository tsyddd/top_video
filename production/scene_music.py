"""Local scene-first music auditions. No network, no model and no automatic rights inference."""
import hashlib
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

def load(p):
    return Path(p).read_text(encoding="utf-8")

def read(p):
    return json.loads(load(p))

def digest(path):
    with Path(path).open("rb") as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
        return h.hexdigest()

def save(p,obj):
    with Path(p).open("x",encoding="utf-8") as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)

def check(test,why):
    if not test:
        raise ValueError(why)

def number(n,lo,hi):
    check(type(n) in (int,float) and math.isfinite(n) and lo<=n<=hi,"时间点不在场景或素材范围内")
    return n

def required(d,*keys):
    for k in keys:
        check(isinstance(d.get(k),str) and d[k].strip(),"缺少非空字段："+k)

def worksheet(plan):
    rows=[]; pos=0
    for i,s in enumerate(plan['scenes'],1):
        duration=number(s['duration_seconds'],.1,3600)
        rows.append(dict(id=i,start=pos,end=pos+duration,action=s['visual'],script_audio=s['audio'],
                         emotion_change='',priority_sound='',intent='',cue_in=None,cue_out=None))
        pos+=duration
    check(rows and 0 < pos <= 3600 and pos==plan['duration_seconds'],"场次总时长不符")
    return {'duration_seconds':pos,'scenes':rows}

def lock(root,plan,marks):
    template=worksheet(read(plan))
    filled=read(marks)
    check(filled.keys()==template.keys() and filled["duration_seconds"]==template["duration_seconds"]
          and len(filled["scenes"])==len(template["scenes"]),"场景标记必须覆盖每场，不加曲名或曲库字段")
    picks=[]
    for s,t in zip(filled["scenes"],template["scenes"]):
        check(s.keys()==t.keys() and all(s[k]==t[k] for k in ('id','start','end','action','script_audio')),
              "场景或台本已改，重新生成标记表")
        required(s,"emotion_change","priority_sound","intent")
        if s["intent"]=="none":
            check(s["cue_in"] is None and s["cue_out"] is None,"无配乐场景须留空进退点")
            continue
        check(s['intent']=='audition',"先标记 none 或 audition，不得在此阶段指定曲目")
        a=number(s["cue_in"],s["start"],s["end"])
        number(s["cue_out"],a+.25,s["end"])
        entry={"file":"","offset":0,"title":"","artist":"","source_url":"","license_url":"","changes":"",
               "fit_to_action":"","rights_evidence":"","published_recording":False,
               "bilibili":False,"youtube":False,"sync_and_edit":False,"external_credit_allowed":False}
        picks.append({"id":s["id"],"A":dict(entry),"B":dict(entry)})
    root.mkdir(parents=True,exist_ok=False)
    save(root/"locked.json",{"plan_path":str(plan.resolve()),"plan_sha":digest(plan),**filled})
    save(root/"tracks.json",{"locked_sha":digest(root/"locked.json"),"cues":picks})

def run(cmd):
    return subprocess.run(cmd,check=True,capture_output=True,text=True).stdout

def probe(path):
    check(path.is_file(),"找不到本地素材："+str(path))
    return json.loads(run(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(path.resolve())]))

def music_candidate(root,track,duration):
    required(track,"file","title","artist","source_url","license_url","changes","fit_to_action","rights_evidence")
    for key in ("published_recording","bilibili","youtube","sync_and_edit","external_credit_allowed"):
        check(track.get(key) is True,"缺少授权确认或不满足片外署名要求："+key)
    check(track.get("in_video_credit_required",False) is False,"需要片内署名的素材不可使用")
    for k in ("source_url","license_url"):
        url=urlsplit(track[k])
        check(url.scheme=="https" and url.hostname,"请记录原发布页与许可 HTTPS 链接")
    check(not re.search(r"/licenses/[^/]*(?:-nd|-nc)(?:-|/|$)",track["license_url"],re.I),
          "不使用 ND 或 NC 许可作为公开商业配乐授权依据")
    path=(root/track["file"]).resolve()
    info=probe(path)
    check(any(s["codec_type"]=="audio" for s in info['streams']),"素材缺音轨")
    number(track["offset"],0,float(info["format"]["duration"])-duration+.01)
    return path

def validate(root):
    locked=read(root/"locked.json")
    check(digest(locked["plan_path"])==locked["plan_sha"],"剧本已变，须重新标场景")
    tracks=read(root/"tracks.json")
    check(digest(root/"locked.json")==tracks["locked_sha"],"场景锁已变")
    choices=[s for s in locked["scenes"] if s["intent"]=="audition"]
    check([t["id"] for t in tracks["cues"]]==[s["id"] for s in choices],"候选与场景不完全匹配")
    paths={}
    for sc,p in zip(choices,tracks["cues"]):
        files=[music_candidate(root,p[k],sc["cue_out"]-sc["cue_in"]) for k in ("A","B")]
        check(digest(files[0])!=digest(files[1]),"A/B 不能是同一录音文件")
        for f in files: paths[str(f)]=digest(f)
    return locked,choices,tracks,paths

def verify_dry(dry,duration):
    info=probe(dry)
    check({"video","audio"}<={s["codec_type"] for s in info["streams"]},"无 BGM 的底片必须保留对白/音效轨")
    check(abs(float(info["format"]["duration"])-duration)<.15,"干声片时长与分镜不合")
    for kind in ("video","audio"):
        stream=next(s for s in info["streams"] if s["codec_type"]==kind)
        check(abs(float(stream["duration"])-duration)<.15,"音画轨时长须与分镜一致")

def mix(root,dry,out,start,duration,cues,preview,music_stem=None):
    # Same dry bed for A/B/control. Normalise only music, not dialogue or Foley.
    args=["ffmpeg","-v","error","-nostdin","-n","-ss",str(start),"-i",str(dry.resolve())]
    graph=["[0:a:0]aresample=48000,aformat=channel_layouts=stereo,atrim=duration="+str(duration)+",asetpts=PTS-STARTPTS[base]"]
    labels=""
    for i,(sc,t) in enumerate(cues,1):
        path=(root/t["file"]).resolve()
        pos=sc["cue_in"]; length=sc["cue_out"]-pos
        args+=["-ss",str(t["offset"]),"-t",str(length),"-i",str(path)]
        fade=min(.3,length/4)
        # Normalize the entire cue, then take its intersection with the audition window.
        graph.append(f"[{i}:a:0]asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo,loudnorm=I=-24:TP=-5:LRA=9,aresample=48000,"
                     f"afade=t=in:d={fade},afade=t=out:st={length-fade}:d={fade},"
                     f"atrim=start={max(0,start-pos)}:duration={duration},asetpts=PTS-STARTPTS,"
                     f"adelay={round(max(0,pos-start)*1000)}:all=1[m{i}]")
        labels+=f"[m{i}]"
    if music_stem is None:
        graph.append(f"[base]{labels}amix=inputs={1+len(cues)}:duration=first:normalize=0,alimiter=limit=0.85:level=false:latency=1[out]")
    else:
        # Produce the isolated track first, then use its exact samples as the final
        # mix input. A silent length anchor supplies both the head and tail.
        score_graph=graph[1:]
        score_graph.append(f"anullsrc=r=48000:cl=stereo:d={duration}[clock]")
        score_graph.append(f"[clock]{labels}amix=inputs={len(cues)+1}:duration=first:normalize=0[musicout]")
        try:
            run(args+["-filter_complex",";".join(score_graph),"-map","[musicout]","-c:a","pcm_f32le",
                      "-t",str(duration),"-map_metadata","-1",str(music_stem.resolve())])
        except subprocess.CalledProcessError as exc:
            raise ValueError(exc.stderr[-1000:]) from exc
        from production.editorial_gate import audio_duration
        check(abs(audio_duration(music_stem)-duration)<.05,"音乐独立轨未按电影时长导出")
        args=["ffmpeg","-v","error","-nostdin","-n","-ss",str(start),"-i",str(dry.resolve()),
              "-i",str(music_stem.resolve())]
        graph=[graph[0],"[base][1:a:0]amix=inputs=2:duration=first:normalize=0,"
               "alimiter=limit=0.85:level=false:latency=1[out]"]
    args+=["-filter_complex",";".join(graph),"-map","0:v:0","-map","[out]","-t",str(duration),
           "-map_metadata","-1","-map_metadata:s","-1","-map_chapters","-1","-sn","-dn",
           "-c:v","libx264" if preview else "copy"]
    if preview: args+=["-preset","veryfast","-crf","22","-threads","2"]
    args+=["-c:a","aac","-b:a","160k","-movflags","+faststart",str(out.resolve())]
    try: run(args)
    except subprocess.CalledProcessError as exc: raise ValueError(exc.stderr[-1000:]) from exc
    verify_dry(out,duration)
    clean_metadata(out)

def clean_metadata(path):
    info=probe(path)
    allowed={"major_brand","minor_version","compatible_brands","encoder","language","handler_name","vendor_id"}
    for item in [info["format"],*info["streams"]]:
        check(set(item.get("tags",{}))<=allowed,"发现未清理的影片或音轨标签")
        for name,value in item.get("tags",{}).items():
            if name=="handler_name":
                check(value in ("VideoHandler","SoundHandler"),"发现非标准轨道署名")
            if name=="encoder":
                check(re.fullmatch(r"Lav[fc][0-9.]+(?: (?:aac|libx264|h264|libx265|hevc))?",value),"发现非标准编码器标签")

def audition(root,dry):
    locked,scenes,tracks,files=validate(root)
    duration=locked["duration_seconds"]
    verify_dry(dry,duration)
    record={"dry":str(dry.resolve()),"dry_sha":digest(dry),"tracks_sha":digest(root/"tracks.json"),
            "files":files,"previews":{}}
    decisions={"choices":[],"picture_credit_free":False,"listened_to_same_picture":False}
    check(not (root/"audition").exists(),"已有试听，重新试听请用新目录")
    with tempfile.TemporaryDirectory(dir=root) as d:
        for sc,group in zip(scenes,tracks["cues"]):
            length=min(20,duration)
            start=max(0,min(duration-length,sc["cue_out"]-.65*length))
            decisions["choices"].append({"id":sc["id"],"select":"","reason":""})
            for k in ("A","B","none"):
                name=f'scene-{sc["id"]}-{k}.mp4'
                mix(root,dry,Path(d)/name,start,length,[] if k=="none" else [(sc,group[k])],True)
                record["previews"][name]=digest(Path(d)/name)
        save(Path(d)/"audition.json",record)
        decisions["audition_sha"]=digest(Path(d)/"audition.json")
        save(Path(d)/"decision.json",decisions)
        target=root/"audition"
        check(not target.exists(),"试听已生成；修改场景或候选时请用新目录")
        Path(d).rename(target)

def finalize(root,output,preview=False,music_stem=None):
    locked,scenes,tracks,files=validate(root)
    folder=root/"audition"
    d=read(folder/"decision.json")
    a=read(folder/"audition.json")
    dry=Path(a["dry"])
    check(d["audition_sha"]==digest(folder/"audition.json") and files==a["files"] and
          a["tracks_sha"]==digest(root/"tracks.json") and digest(dry)==a["dry_sha"],"底片、试听或候选已变，重新试听")
    check(all(digest(folder/k)==v for k,v in a["previews"].items()),"试听文件已改变")
    if preview:
        check(output.name.endswith(".draft.mp4"),"未确认只能导出 .draft.mp4 样片")
    check(preview or (d.get("picture_credit_free") is True and d.get("listened_to_same_picture") is True),
          "须实际听验、核对画面无署名和授权文字；不能用测量值冒充试听")
    check([c["id"] for c in d["choices"]]==[s["id"] for s in scenes],"逐场完成试听选择")
    check(output.suffix.lower()==".mp4","输出必须是 MP4")
    cues=[]; credits=[]
    for sc,group,c in zip(scenes,tracks["cues"],d["choices"]):
        required(c,"reason")
        check(c["select"] in ("A","B","none"),"选择 A、B 或 none")
        if c["select"]=="none": continue
        t=group[c["select"]]
        cues.append((sc,t))
        credits.append(f'{t["title"]} — {t["artist"]}\n原始发布：{t["source_url"]}\n许可：{t["license_url"]}\n修改：{t["changes"]}；截取、响度调整、淡入淡出与混音')
    side=output.with_suffix(".credits.txt"); receipt=output.with_suffix(".sound.json")
    output.parent.mkdir(parents=True,exist_ok=True)
    targets=[output,side,receipt]
    if music_stem is not None:
        check(not preview and music_stem.suffix.lower()==".wav","仅 sound-finalize 可分出 WAV 音乐独立轨")
        check(music_stem.parent.is_dir(),"音乐独立轨的目录必须已存在")
        targets.append(music_stem)
    check(len({p.resolve() for p in targets})==len(targets),"输出文件路径冲突")
    check(not any(p.exists() or p.is_symlink() for p in targets),"不覆盖既有视频、声明或审查凭据")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/output.name
        staged_stem=Path(tmp)/"isolated-music.wav" if music_stem is not None else None
        mix(root,dry,stage,0,locked["duration_seconds"],cues,False,staged_stem)
        (Path(tmp)/side.name).write_text("\n\n".join(dict.fromkeys(credits))+"\n" if credits else "本片未使用背景音乐。\n",encoding="utf-8")
        save(Path(tmp)/receipt.name,{"video_sha":digest(stage),"credit_sha":digest(Path(tmp)/side.name),
             "decision_sha":digest(folder/"decision.json"),"cue_intervals":[[s["cue_in"],s["cue_out"]] for s,_ in cues],
             "contract":"editorial-v2","music_stem_sha256":digest(staged_stem) if staged_stem else None,
             "music_source_sha256":sorted({files[str((root/t["file"]).resolve())] for _,t in cues}),
             "music_cues":[{"source_sha256":files[str((root/t["file"]).resolve())],
                            "start":s["cue_in"],"end":s["cue_out"],"offset":t["offset"]}
                           for s,t in cues]})
        if staged_stem:
            # Exclusive open prevents clobbering across directories or by concurrent runs.
            with staged_stem.open("rb") as infile,music_stem.open("xb") as outfile:
                shutil.copyfileobj(infile,outfile)
        for item in ((side,output) if preview else (side,receipt,output)): (Path(tmp)/item.name).replace(item)
        if preview: print("未完成听验，仅输出样片；无放行凭据。")

def release_check(video):
    check(video.with_suffix(".sound.json").is_file(),"缺少音乐放行凭据，试听样片不能交付为审查成片")
    receipt=read(video.with_suffix(".sound.json"))
    check(receipt["video_sha"]==digest(video) and receipt["credit_sha"]==digest(video.with_suffix(".credits.txt")),
          "请重新生成音乐候选，或恢复匹配的片外授权说明")
    clean_metadata(video)
    return "本片配乐区间（秒，空数组代表有意全片无配乐）："+json.dumps(receipt["cue_intervals"])
