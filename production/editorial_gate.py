"""Deterministic editorial evidence gate; no model calls or listening claims."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

EPS = 0.002
STEM_EDGE = 0.15
SILENCE_DB = -55
SILENCE_MIN = 0.35
MUSIC = {"score", "diegetic"}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def n(value, low=0, high=3600):
    need(type(value) in (int, float) and math.isfinite(value) and low <= value <= high,
         f"非法数值 {value!r}，范围 {low}–{high}")
    return float(value)


def txt(obj, *keys):
    for key in keys:
        need(isinstance(obj.get(key), str) and obj[key].strip(), f"缺少文字：{key}")


def names(value):
    need(isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value),
         "标识列表必须由非空字符串组成")
    need(len(value) == len(set(value)), "重复标识")
    return set(value)


def span(row, duration):
    a, b = n(row["start"], 0, duration), n(row["end"], 0, duration)
    need(b > a, "区间长度须大于零")
    return a, b


def story_beats(story):
    duration = n(story["duration_seconds"], 0.1)
    beats = story["beats"]
    need(isinstance(beats, list) and len(beats) >= 2, "至少两个连续叙事节拍")
    known = names(story.get("initial_knowledge", []))
    ids = {}
    edges = {}
    prev = 0
    for idx, beat in enumerate(beats):
        txt(beat, "id", "goal", "action", "outcome")
        ident = beat["id"]
        need(ident not in ids, f"重复节拍 {ident}")
        start, end = span(beat, duration)
        need(abs(start-prev) <= EPS, f"{ident}: 叙事时间不连续")
        cause = names(beat["cause"])
        need(cause <= ids.keys() and bool(cause) == bool(idx),
             f"{ident}: 第一拍不引用原因，后续须引用已发生的节拍")
        used = names(beat.get("knowledge_in", []))
        need(used <= known, f"{ident}: 角色先用后知 {sorted(used-known)}")
        learned = names(beat.get("learns", []))
        if "because" in beat:
            txt(beat, "because")
        if "knowledge_evidence" in beat:
            evidence=beat["knowledge_evidence"]
            need(isinstance(evidence,dict) and evidence.keys()==learned and
                 all(isinstance(v,str) and v.strip() for v in evidence.values()),
                 f"{ident}: 每个新事实须附本节拍可见或可听证据")
        known |= learned
        ids[ident] = (start, end)
        edges[ident] = cause
        prev = end
    need(abs(prev-duration) <= EPS, "末拍未到达影片结束")
    turn = story["turn"]
    txt(turn, "beat", "choice", "consequence")
    need(turn["beat"] in ids and turn["beat"] != beats[0]["id"], "转折须发生于开场之后")
    ancestors = set()
    frontier = list(edges[beats[-1]["id"]])
    while frontier:
        ident = frontier.pop()
        if ident not in ancestors:
            ancestors.add(ident)
            frontier.extend(edges[ident])
    need(turn["beat"] in ancestors or turn["beat"] == beats[-1]["id"], "结尾没有承接转折")
    payoffs = story["payoffs"]
    need(isinstance(payoffs, list) and payoffs, "至少标出一组可见伏笔与回收")
    for row in payoffs:
        txt(row, "setup", "payoff", "clue", "reinterpretation")
        s, p = row["setup"], row["payoff"]
        need(s in ids and p in ids and ids[s][0] < ids[p][0], "伏笔必须先于回收")
    return duration, ids


def merge(ranges):
    result = []
    for a, b in sorted(ranges):
        if b <= a:
            continue
        if result and a <= result[-1][1] + 1e-8:
            result[-1] = (result[-1][0], max(b, result[-1][1]))
        else:
            result.append((a, b))
    return result


def missing(a, b, ranges, tolerance=EPS):
    cursor = a
    holes = []
    for x, y in ranges:
        if y <= cursor or x >= b:
            continue
        if x-cursor > tolerance:
            holes.append((cursor, x))
        cursor = max(cursor, min(b, y))
    if b-cursor > tolerance:
        holes.append((cursor, b))
    return holes


def audio_duration(path):
    need(path.is_file(), f"缺少本地音源：{path}")
    p = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                        "-of", "json", str(path.resolve())], capture_output=True,
                       text=True, check=True, timeout=40)
    info = json.loads(p.stdout)
    streams = info["streams"]
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    need(audio is not None, f"缺少音轨：{path}")
    duration = audio.get("duration")
    if duration in (None, "N/A") and all(s["codec_type"] == "audio" for s in streams):
        duration = info["format"].get("duration")
    try:
        return n(float(duration), 0.001, 86400)
    except (TypeError, ValueError):
        raise ValueError(f"无法核实音频轨真实时长：{path}") from None


def music_evidence(plan, duration, beats, base=Path("."), probe=audio_duration):
    need(abs(n(plan["duration_seconds"])-duration) <= EPS, "配乐单时长与叙事表不一致")
    windows = plan["windows"]
    need(isinstance(windows, list), "windows 必须是数组")
    per_beat = {i: [] for i in beats}
    for row in windows:
        txt(row, "beat", "kind", "reason")
        ident = row["beat"]
        need(ident in beats and row["kind"] in ("music", "quiet"), "不明节拍或配乐需求")
        a, b = span(row, duration)
        start, end = beats[ident]
        need(start-EPS <= a < b <= end+EPS, f"{ident}: 配乐需求超出节拍")
        per_beat[ident].append((a, b))
    for ident, limits in beats.items():
        pos = limits[0]
        for a, b in sorted(per_beat[ident]):
            need(abs(a-pos) <= EPS, f"{ident}: 配乐需求或有意留白须无漏、无交叠")
            pos = b
        need(abs(pos-limits[1]) <= EPS, f"{ident}: 未标明末段要音乐还是有意留白")
    sources = {}
    effective = []
    early = []
    for row in plan["cues"]:
        txt(row, "role", "file")
        role = row["role"]
        need(role in MUSIC or role == "foley", f"未知声音类别：{role}")
        a, b = span(row, duration)
        offset = n(row["offset"], 0, 86400)
        gain = n(row.get("gain_db", 0), -120, 24)
        if role not in MUSIC:
            continue
        source = (base/row["file"]).resolve()
        if source not in sources:
            sources[source] = probe(source)
        src_end = sources[source]
        stop = min(b, a + max(0, src_end-offset))
        if b-stop > EPS:
            early.append({"source": row["file"], "requested": [a,b], "actual_end": stop})
        if gain > SILENCE_DB:
            effective.append((a, stop))
    effective = merge(effective)
    holes, quiet_conflicts = [], []
    for row in windows:
        a, b = row["start"], row["end"]
        if row["kind"] == "music":
            holes += [{"beat": row["beat"], "start": x, "end": y}
                      for x,y in missing(a,b,effective)]
        else:
            for x,y in effective:
                if min(b,y)-max(a,x) > EPS:
                    quiet_conflicts.append({"beat":row["beat"],"start":max(a,x),"end":min(b,y)})
    promised = sum(row["end"]-row["start"] for row in windows if row["kind"] == "music")
    return {"planned_music_seconds": round(promised,4),
            "planned_quiet_seconds": round(duration-promised,4),
            "effective_music_seconds": round(sum(b-a for a,b in effective),4),
            "effective_music_intervals": effective, "uncovered":holes,
            "quiet_conflicts":quiet_conflicts, "early_ending_sources":early}, sources


def stem_evidence(path, duration, windows):
    actual = audio_duration(path)
    need(abs(actual-duration) <= STEM_EDGE, "音乐独立轨时长与时间线不符")
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-v", "info",
                        "-i", str(path.resolve()), "-map", "0:a:0", "-af",
                        f"silencedetect=noise={SILENCE_DB}dB:d={SILENCE_MIN}",
                        "-f", "null", "-"], check=True, capture_output=True, text=True, timeout=150)
    silence, active_start = [], None
    for kind, val in re.findall(r"silence_(start|end):\s*([-+\d.eE]+)", p.stderr):
        at = max(0.0,min(duration,float(val)))
        if kind == "start":
            active_start = at
        elif active_start is not None:
            silence.append((active_start, at))
            active_start = None
    if active_start is not None:
        silence.append((active_start, duration))
    audible = missing(0,duration,merge(silence),0)
    gap, quiet_leak = [], []
    for row in windows:
        a,b = row["start"],row["end"]
        if row["kind"] == "music":
            for x,y in silence:
                if min(b,y)-max(a,x) > STEM_EDGE:
                    gap.append({"beat":row["beat"],"start":max(a,x),"end":min(b,y)})
        else:
            for x,y in audible:
                if min(b,y)-max(a,x) > SILENCE_MIN:
                    quiet_leak.append({"beat":row["beat"],"start":max(a,x),"end":min(b,y)})
    return {"silences":silence, "unexpected_music_silence":gap,
            "quiet_leak":quiet_leak, "threshold_db":SILENCE_DB,
            "min_detectable_silence_seconds":SILENCE_MIN}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def preflight(story_path, music_path, stem_path=None):
    story, music = read(story_path),read(music_path)
    duration,beats = story_beats(story)
    score,sources = music_evidence(music,duration,beats,music_path.parent)
    source_shas={path:digest(path) for path in sources}
    plan_cues=[{"source_sha256":source_shas[(music_path.parent/row["file"]).resolve()],
                "start":row["start"],"end":row["end"],"offset":row["offset"]}
               for row in music["cues"] if row["role"] in MUSIC]
    report = {"schema":"editorial-evidence-v2","duration_seconds":duration,
              "story_sha256":digest(story_path),"music_plan_sha256":digest(music_path),
              "source_sha256":{row["file"]:source_shas[(music_path.parent/row["file"]).resolve()]
                                for row in music["cues"] if row["role"] in MUSIC},
              "plan_cues":plan_cues,
              "story_structure":"validated_fields_and_order_only",
              "music":score,"stem":None,"human_listening":"not_verified",
              "release_approved":False}
    if stem_path:
        report["stem"] = {"sha256":digest(stem_path),
                          **stem_evidence(stem_path,duration,music["windows"])}
    failed = bool(score["uncovered"] or score["quiet_conflicts"] or score["early_ending_sources"])
    if report["stem"]:
        failed |= bool(report["stem"]["unexpected_music_silence"] or report["stem"]["quiet_leak"])
    report["status"] = "blocked" if failed else "measured" if stem_path else "pending_stem"
    return report


def verify_release(session, video, sound_receipt):
    """Replay technical evidence and validate the human-supplied listening record."""
    pre = session/"editorial-report.json"
    stem = session/"music-stem.wav"
    comparison = preflight(session/"story.json", session/"music-plan.json",stem)
    need(comparison["status"] == "measured", "配乐覆盖或独立音乐轨预检没有通过")
    need(read(pre) == json.loads(json.dumps(comparison)), "预检报告、分镜或音轨已经变更")
    need(sound_receipt.get("music_stem_sha256") == comparison["stem"]["sha256"],
         "缺少从该最终混音分出的同源音乐轨")
    need(set(sound_receipt.get("music_source_sha256", []))
         == set(comparison["source_sha256"].values()), "实际混音曲源与配乐单不符")
    sortkey=lambda c:(c["source_sha256"],c["start"],c["end"],c["offset"])
    need(sorted(sound_receipt.get("music_cues",[]),key=sortkey)
         == sorted(comparison["plan_cues"],key=sortkey),
         "实际混音的进退点或源偏移与配乐单不符")
    listen = read(session/"listening.json")
    need(listen.get("method") == "human_listening" and
         listen.get("entire_final_listened") is True and
         listen.get("same_picture_ab_control_listened") is True,
         "须据实记录最终全片和同画面 A/B/无配乐试听；数值不能替代听声")
    need(listen.get("video_sha256") == digest(video) and
         listen.get("preflight_sha256") == digest(pre),
         "听验必须对应这份预检和同一份最终候选")
    notes = listen.get("notes")
    need(isinstance(notes,list) and len(notes)>=2, "请在两个不同时间点记录听验观察")
    timestamps = set()
    for note in notes:
        timestamps.add(n(note["time"],0,comparison["duration_seconds"]))
        txt(note,"observation")
    need(len(timestamps)>=2,"听验记录必须对应两个不同时间点")
    score=comparison["music"]
    return (f"逐场配乐机械覆盖：{score['effective_music_seconds']} 秒；"
            f"计划留白：{score['planned_quiet_seconds']} 秒。"
            "同源音乐轨验证、最终候选人工听验记录已核对；"
            "仍需独立审片确认叙事和音乐效果。")


def add_cli(parser):
    parser.add_argument("--story",type=Path,required=True)
    parser.add_argument("--music-plan",type=Path,required=True)
    parser.add_argument("--music-stem",type=Path)
    parser.add_argument("--report",type=Path,required=True)


def run_cli(a):
    report = preflight(a.story,a.music_plan,a.music_stem)
    a.report.parent.mkdir(parents=True,exist_ok=True)
    with a.report.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n")
    print(f'配乐机械预检：{report["status"]}；不等于实际听验或放行。')
    return 0 if report["status"] == "measured" else 3


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_cli(parser)
    raise SystemExit(run_cli(parser.parse_args()))
