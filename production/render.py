#!/usr/bin/env python3
"""Build a timed SVG/GSAP animatic or render a trusted authored HyperFrames project."""
from __future__ import annotations
from argparse import ArgumentParser
from array import array
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import wave

HERE = Path(__file__).resolve().parent
RATE = 22050
FPS = 12
PRESETS = ("quiet_suspense", "bright_adventure", "minimal_editorial")


def seconds(value, where):
    if type(value) not in (float, int) or not 0.5 <= value <= 1800:
        raise ValueError(f"{where}: expected a finite duration from 0.5 to 1800 seconds")
    return float(value)


def required_text(obj, key, location):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{location}.{key}: expected a non-empty string")
    return value.strip()


def pages(caption):
    """Fit CJK/Latin captions into two lines. CSS uses 832px at 32px per em."""
    lines = []
    for paragraph in caption.splitlines():
        current, width = "", 0
        for char in paragraph.strip():
            unit = 2 if unicodedata.east_asian_width(char) in "WFA" else 1.35
            if current and width + unit > 44:
                lines.append(current)
                current, width = "", 0
            current += char
            width += unit
        if current:
            lines.append(current)
    return ["\n".join(lines[i:i + 2]) for i in range(0, len(lines), 2)]


def classify(visual):
    for kind, keys in [
        ("dawn", r"晨光|日出|黎明|清晨|天亮|朝阳|dawn|sunrise"),
        ("rain", r"雨|rain|drizzle"),
        ("train", r"列车|火车|铁路|车窗|地铁|高铁|train|railway"),
        ("coast", r"海面|海边|海上|码头|船灯|coast|harbor|sea"),
    ]:
        if re.search(keys, visual, re.I):
            return kind
    return "night"


def load_plan(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Plan must be a JSON object")
    for key in ("title", "logline"):
        required_text(data, key, "plan")
    if data.get("preview_preset", "quiet_suspense") not in PRESETS:
        raise ValueError("Unknown preview_preset")
    total = seconds(data.get("duration_seconds"), "plan.duration_seconds")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 300:
        raise ValueError("plan.scenes: expected 1–300 scenes")
    for i, item in enumerate(scenes):
        label = f"scenes[{i}]"
        if not isinstance(item, dict):
            raise ValueError(f"{label}: expected object")
        for key in ("caption", "visual", "audio"):
            required_text(item, key, label)
        seconds(item.get("duration_seconds"), label + ".duration_seconds")
        item["kind"] = classify(item["visual"])
        item["pages"] = pages(item["caption"])
    if abs(math.fsum(s["duration_seconds"] for s in scenes) - total) > 0.001:
        raise ValueError("Sum of scene durations does not match plan.duration_seconds")
    return data


def write_music(path, scenes, preset="quiet_suspense"):
    """Synthesize original low-volume cues. No voice synthesis, tracks or API calls."""
    rng = random.Random(628)
    position, elapsed = 0, 0.0
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        for i, scene in enumerate(scenes):
            elapsed += scene["duration_seconds"]
            count = round(elapsed * RATE) - position
            position += count
            cue = scene["audio"]
            if re.search(r"静音|无声|无音乐|静默|silent|silence|no music|mute", cue, re.I):
                out.writeframes(bytes(2 * count))
                continue
            if re.search(r"(退出|关掉音乐|配乐停).*?(三下|三声)", cue) and re.search(r"敲",cue):
                bed=array("h",[0])*count
                for at in (.85, 1.2, 1.8):
                    offset=round(at*RATE)
                    for j in range(max(0,min(round(.16*RATE),count-offset))):
                        t=j/RATE
                        bed[offset+j]=round(11000*math.exp(-t*37)*math.sin(2*math.pi*142*t))
                if sys.byteorder=="big": bed.byteswap()
                out.writeframes(bed.tobytes())
                continue
            notes = ((50, 57, 64, 66), (47, 54, 62, 69), (43, 50, 59, 64), (45, 52, 61, 66))[i % 4]
            if scene["kind"] == "dawn":
                notes = (50, 57, 66, 74)
            rain = re.search(r"雨|rain", cue, re.I)
            pulse = re.search(r"鼓|节拍|列车|beat|knock|敲门|敲击", cue, re.I)
            if rain or pulse:
                bed = array('h', [rng.randrange(-270, 271) if rain else 0 for _ in range(count)])
            else:
                bed = array('h', [0]) * count
            step = {"quiet_suspense":.72,"bright_adventure":.43,"minimal_editorial":.60}[preset]
            for beat in range(math.ceil(count / RATE / step)):
                start = round(beat * step * RATE)
                midi = notes[(0, 2, 1, 3, 2, 1, 3, 2)[beat % 8]]
                w = 2 * math.pi * 440 * 2 ** ((midi - 69) / 12) / RATE
                length = min(count - start, round(1.8 * RATE))
                for j in range(length):
                    t = j / RATE
                    amp = min(1, t * 80, (length - j) / RATE * 8)
                    sample = 5500 * math.exp(-2.2 * t) * (math.sin(j*w) + .18*math.sin(j*w*2.003))
                    if pulse and t < .18:
                        sample += 6400 * math.exp(-28*t) * math.sin(2*math.pi*(89*t+1-math.exp(-48*t)))
                    bed[start + j] += round(amp * sample)
            if sys.byteorder == "big":
                bed.byteswap()
            out.writeframes(bed.tobytes())


def tool_path(custom):
    if custom:
        choices = [custom]
    else:
        choices = [str(HERE / "node_modules" / ".bin" / name)
                   for name in ("hyperframes", "hyperframes.cmd")] + ["hyperframes"]
    for choice in choices:
        value = shutil.which(choice)
        if value:
            return Path(value).absolute()
    raise ValueError("HyperFrames CLI not found. Run npm ci --prefix production or pass --hyperframes.")


def make_project(path, plan, cli):
    paths = [HERE / "node_modules", cli.parent.parent, cli.resolve().parent.parent.parent]
    for modules in paths:
        gsap = modules / "gsap" / "dist" / "gsap.min.js"
        if gsap.is_file():
            break
    else:
        raise ValueError("GSAP not found. Run npm ci --prefix production.")
    path.mkdir()
    shutil.copyfile(gsap, path / "gsap.min.js")
    # The plan is data only. Neither HTML nor JavaScript from scene descriptions is executed.
    payload = json.dumps(plan, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    template = (HERE / "animatic.html").read_text(encoding="utf-8")
    html = template.replace("__SECONDS__", str(plan["duration_seconds"])).replace("__PLAN__", payload)
    (path / "index.html").write_text(html, encoding="utf-8")
    write_music(path / "score.wav", plan["scenes"], plan.get("preview_preset", "quiet_suspense"))


def verify(path, expected, draft):
    proc = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                           "-of", "json", str(path)], check=True, capture_output=True)
    result = json.loads(proc.stdout)
    vid = next((s for s in result["streams"] if s["codec_type"] == "video"), None)
    aud = next((s for s in result["streams"] if s["codec_type"] == "audio"), None)
    if not vid or (draft and not aud):
        raise ValueError("Missing required video/audio stream")
    duration = float(vid.get("duration", result["format"]["duration"]))
    if abs(duration - expected) > .15:
        raise ValueError(f"Rendered duration {duration}s; expected {expected}s")
    if draft and abs(float(aud["duration"]) - expected) > .15:
        raise ValueError("Audio duration does not match plan")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
                    "-map", "0:v:0", "-map", "0:a?", "-f", "null", "-"], check=True)
    return {"mode": "animatic" if draft else "authored", "seconds": duration,
            "width": vid["width"], "height": vid["height"], "video": vid["codec_name"],
            "audio": aud["codec_name"] if aud else None, "bytes": path.stat().st_size}


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--plan", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--project", type=Path, help="Trusted authored HyperFrames project, bypassing the animatic template")
    ap.add_argument("--hyperframes", help="Path or executable name of official HyperFrames CLI")
    ap.add_argument("--workers", type=int, choices=range(1, 9), default=2)
    ap.add_argument("--validate-only", action="store_true", help="Check the plan and exit before rendering")
    args = ap.parse_args()
    plan = load_plan(args.plan)
    if args.project and not (args.project / "index.html").is_file():
        raise ValueError("--project must name a directory containing index.html")
    if args.output.suffix.lower() != ".mp4":
        raise ValueError("--output must end in .mp4")
    if args.validate_only:
        print(json.dumps({"valid": True, "scene_count": len(plan["scenes"]),
                          "duration_seconds": plan["duration_seconds"]}))
        return
    if not args.project:
        for i, sc in enumerate(plan["scenes"]):
            if sc["duration_seconds"] / len(sc["pages"]) < 1:
                raise ValueError(f"scenes[{i}]: fewer than 1 second per subtitle page; shorten text or extend scene")
    cli = tool_path(args.hyperframes)
    for tool in ("ffmpeg", "ffprobe", "node"):
        if not shutil.which(tool):
            raise ValueError(f"Missing dependency: {tool}")
    output = args.output.absolute()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".weekly-render-", dir=output.parent) as temp:
        work = Path(temp)
        if args.project:
            project = args.project.resolve()
        else:
            project = work / "composition"
            make_project(project, plan, cli)
        candidate = work / "verified.mp4"
        cmd = [str(cli), "render", str(project), "--output", str(candidate),
               "--workers", str(args.workers), "--no-browser-gpu", "--crf", "22"]
        if not args.project:
            cmd.extend(["--fps", str(FPS)])
        env = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1")
        subprocess.run(cmd, check=True, env=env, stdout=sys.stderr)
        report = verify(candidate, plan["duration_seconds"], not args.project)
        os.replace(candidate, output)
    print(json.dumps({"output": str(output), **report}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"render: {exc}", file=sys.stderr)
        sys.exit(1)
