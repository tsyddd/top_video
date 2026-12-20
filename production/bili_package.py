"""Offline Bilibili package export, reconstructed from the saved workflow handoff.
No login, upload, network or publication. The creator reviews the package.
"""
from pathlib import Path
import json, os, zipfile, tempfile
from .scene_music import release_check, digest, probe, check

def package(video, cover_4x3, cover_16x9, brief_path, output):
    video, cover_4x3, cover_16x9, brief_path, output = map(Path, (video, cover_4x3, cover_16x9, brief_path, output))
    check(video.suffix.lower()==".mp4" and ".draft" not in video.stem.lower() and "unreviewed" not in video.stem.lower(), "不打包未审草稿")
    release_check(video)
    brief=json.loads(brief_path.read_text(encoding="utf-8"))
    for field in ("title","description","section","local_qa"):
        check(isinstance(brief.get(field),str) and bool(brief[field].strip()), "缺少 "+field)
    tags=brief.get("tags")
    check(isinstance(tags,list) and 0<len(tags)<=10 and all(isinstance(t,str) and t.strip() for t in tags), "标签须为 1–10 个非空文本")
    check(brief.get("ai_generated") is True, "请确认 AI 生成内容标识")
    for cover,w,h in ((cover_4x3,4,3),(cover_16x9,16,9)):
        check(cover.suffix.lower() in (".jpg",".jpeg"), "封面须是 JPEG")
        streams=[s for s in probe(cover)["streams"] if s["codec_type"]=="video"]
        check(len(streams)==1 and streams[0].get("codec_name")=="mjpeg", "封面须是可解码 JPEG")
        check(streams[0]["width"]*h==streams[0]["height"]*w, f"封面比例须为 {w}:{h}")
    check(output.suffix.lower()==".zip" and not output.exists() and not output.is_symlink(), "输出须为未占用的 ZIP")
    extra=brief.get("additional_credits",[])
    check(isinstance(extra,list) and all(isinstance(c,str) and c.strip() for c in extra), "额外署名须为文本列表")
    credits=video.with_suffix(".credits.txt").read_text(encoding="utf-8").strip()+"\n"
    if extra: credits+="\n"+"\n\n".join(extra)+"\n"
    post=(f"标题：{brief['title']}\n\n分区（提交前确认；发布后不支持手动修改）：{brief['section']}\n"
          f"简介：\n{brief['description']}\n\n标签：{' / '.join(tags)}\n\n"
          "AI 声明：勾选含有 AI 生成内容。\n\n片外署名（复制到简介）：\n"+credits)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        temp=Path(td)/output.name
        with zipfile.ZipFile(temp,"w",compression=zipfile.ZIP_DEFLATED) as z:
            z.write(video,"video.mp4"); z.write(cover_4x3,"cover-4x3.jpg"); z.write(cover_16x9,"cover-16x9.jpg")
            z.writestr("post.txt",post); z.writestr("credits.txt",credits)
            z.writestr("README.txt","在 B 站创作中心自己登录并提交；确认分区、话题、版权、AI 声明。\n本工具不上传或发布。\n本地质检说明："+brief["local_qa"]+"\n")
            z.writestr("video.sha256",digest(video)+"  video.mp4\n")
        with zipfile.ZipFile(temp) as z:
            check(z.testzip() is None,"压缩包校验未通过")
        # exclusive destination creation: never overwrite.
        os.link(temp,output)
    return output
