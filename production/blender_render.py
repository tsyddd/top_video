#!/usr/bin/env python3
"""Render a vetted Blender scene to a verified H.264 MP4; no model calls."""
from __future__ import annotations

import argparse
import array
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import wave

DEMO = Path(__file__).with_name("blender_demo.py")


def run(command: list[str], timeout: int) -> None:
    subprocess.run(command, check=True, timeout=timeout)


def blender_side(config_file: Path) -> None:
    # Blender's own Python runtime imports bpy; host Python does not require it.
    import bpy
    cfg = json.loads(config_file.read_text(encoding="utf-8"))
    scene = bpy.context.scene
    render = scene.render
    if cfg["fps"] is not None:
        render.fps = cfg["fps"]
        render.fps_base = 1.0
    if cfg["engine"]:
        render.engine = cfg["engine"]
        if render.engine == "CYCLES":
            scene.cycles.device = "CPU"
    scene.frame_step = 1
    if scene.camera is None or not (0 <= scene.frame_start <= scene.frame_end):
        raise ValueError("需要激活的相机和非负的连续帧范围")
    total = scene.frame_end - scene.frame_start + 1
    if total > cfg["max_frames"]:
        raise ValueError(f"场景有 {total} 帧，超过 --max-frames {cfg['max_frames']}")
    fps = render.fps / render.fps_base
    width = render.resolution_x * render.resolution_percentage // 100
    height = render.resolution_y * render.resolution_percentage // 100
    if max(width, height) > cfg["max_side"] or min(width, height) < 2:
        raise ValueError("场景输出分辨率超出范围；请调整 Blender 场景")
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGB"
    render.image_settings.color_depth = "8"
    render.use_file_extension = True
    render.use_multiview = False
    render.filepath = cfg["prefix"]
    render.threads_mode = "FIXED"
    render.threads = cfg["threads"]
    # The runner exports the actual 3D scene, not a custom video-sequencer edit.
    render.use_sequencer = False
    bpy.ops.render.render(animation=True, scene=scene.name)
    Path(cfg["metadata"]).write_text(json.dumps({
        "fps": fps, "frames": total, "width": width, "height": height,
        "frame_start": scene.frame_start, "frame_end": scene.frame_end,
        "engine": render.engine, "blender_version": bpy.app.version_string,
    }), encoding="utf-8")


def demo_audio(path: Path, seconds: float) -> None:
    """Original simple suspended pad and wood knocks, generated locally."""
    rate = 44100
    events = (seconds * .53, seconds * .53 + .19, seconds * .53 + .51)
    buf = array.array("h")
    for i in range(round(rate * seconds)):
        t = i / rate
        gain = min(1.0, t / .42, max(0.0, (seconds - t) / .8))
        duck = .39 if events[0] - .05 < t < events[-1] + .4 else 1
        tone = sum(math.sin(2 * math.pi * f * t) for f in (82.41, 123.47, 164.81, 246.94))
        tap = sum(math.exp(-44 * d) * (.11 * math.sin(2 * math.pi * 131 * d) +
                  .09 * math.sin(2 * math.pi * 337 * d))
                  for event in events if 0 <= (d := t - event) < .18)
        buf.append(round(32767 * (tone * .035 * gain * duck + tap)))
    if sys.byteorder != "little":
        buf.byteswap()
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "NONE"))
        out.writeframes(buf.tobytes())


def verify_video(path: Path, ffprobe: str, ffmpeg: str, expected: dict, audio: bool, timeout: int) -> dict:
    probe = subprocess.run([ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                           check=True, capture_output=True, text=True, timeout=timeout)
    data = json.loads(probe.stdout)
    video = next((s for s in data.get("streams", []) if s["codec_type"] == "video"), None)
    sound = next((s for s in data.get("streams", []) if s["codec_type"] == "audio"), None)
    if video is None or video["codec_name"] != "h264" or int(video.get("nb_frames", -1)) != expected["frames"]:
        raise ValueError("MP4 视频流不存在，或帧数/编码不匹配")
    if int(video["width"]) != expected["width"] + expected["width"] % 2 or int(video["height"]) != expected["height"] + expected["height"] % 2:
        raise ValueError("MP4 分辨率不匹配")
    if audio and (sound is None or sound["codec_name"] != "aac"):
        raise ValueError("未找到预期的 AAC 音轨")
    duration = float(data["format"]["duration"])
    if abs(duration - expected["frames"] / expected["fps"]) > .1:
        raise ValueError("MP4 时长与时间轴不匹配")
    run([ffmpeg, "-hide_banner", "-loglevel", "error", "-xerror", "-i", str(path), "-f", "null", "-"], timeout)
    return {**expected, "duration_seconds": duration,
            "width": int(video["width"]), "height": int(video["height"]),
            "audio": sound is not None, "bytes": path.stat().st_size}


def _executable(spec: str) -> str:
    candidate = shutil.which(spec)
    if not candidate:
        raise FileNotFoundError(f"找不到可执行程序：{spec}")
    return candidate


def _input(path: Path | None, suffix: str | None = None) -> Path | None:
    if path is None:
        return None
    resolved = path.resolve(strict=True)
    if not resolved.is_file() or (suffix and resolved.suffix.lower() != suffix):
        raise ValueError(f"不是有效的输入文件：{path.name}")
    return resolved


def render_blender(*, output: Path, demo: bool = False, script: Path | None = None,
                   blend: Path | None = None, audio: Path | None = None, fps: int | None = None,
                   threads: int = 2, blender: str = "blender", ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe",
                   engine: str | None = None, max_frames: int = 3000, max_side: int = 2560,
                   timeout: int = 900, mute_demo: bool = False) -> dict:
    if sum((demo, script is not None, blend is not None)) != 1:
        raise ValueError("需要选择 demo、script 或 blend")
    if not 1 <= threads <= 32 or (fps is not None and not 1 <= fps <= 60) or min(max_frames, max_side, timeout) < 1:
        raise ValueError("线程、帧率、时限或渲染上限不合法")
    output = output.expanduser().resolve()
    if output.suffix.lower() != ".mp4":
        raise ValueError("输出必须为 .mp4")
    if output.exists():
        raise FileExistsError(f"不覆盖已有成片：{output}")
    if engine is not None and engine not in ("BLENDER_WORKBENCH", "BLENDER_EEVEE_NEXT", "CYCLES"):
        raise ValueError("不支持的 Blender 引擎")
    blender, ffmpeg, ffprobe = map(_executable, (blender, ffmpeg, ffprobe))
    script = _input(DEMO if demo else script, ".py")
    blend = _input(blend, ".blend")
    audio = _input(audio)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".blender-job-", dir=output.parent) as tmp:
        work = Path(tmp)
        metadata = work / "metadata.json"
        config = work / "job.json"
        config.write_text(json.dumps({"fps": fps, "threads": threads, "engine": engine, "max_frames": max_frames,
                                      "max_side": max_side, "prefix": str(work / "frame-"),
                                      "metadata": str(metadata)}), encoding="utf-8")
        cmd = [blender, "-b", "--factory-startup", "--disable-autoexec", "-t", str(threads),
               "--python-exit-code", "24"]
        if blend is not None:
            cmd += [str(blend)]
        if script is not None:
            cmd += ["--python", str(script)]
        cmd += ["--python", str(Path(__file__).resolve()), "--", "--blender-job", str(config)]
        run(cmd, timeout)
        expected = json.loads(metadata.read_text(encoding="utf-8"))
        actual = {p.name for p in work.glob("frame-*.png")}
        target = {f"frame-{n:04d}.png" for n in range(expected["frame_start"], expected["frame_end"] + 1)}
        if actual != target:
            raise ValueError("Blender 帧序列缺失或不连续")
        duration = expected["frames"] / expected["fps"]
        if audio is None and demo and not mute_demo:
            audio = work / "local_score.wav"
            demo_audio(audio, duration)
        partial = work / "validating.mp4"
        enc = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror",
               "-framerate", str(expected["fps"]), "-start_number", str(expected["frame_start"]),
               "-i", str(work / "frame-%04d.png"), "-threads", str(threads)]
        if audio:
            enc += ["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-af", "apad",
                    "-c:a", "aac", "-b:a", "128k"]
        else:
            enc += ["-map", "0:v:0", "-an"]
        enc += ["-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-t", f"{duration:.9f}",
                str(partial)]
        run(enc, timeout)
        result = verify_video(partial, ffprobe, ffmpeg, expected, audio is not None, timeout)
        if output.exists():
            raise FileExistsError(f"不覆盖已有成片：{output}")
        os.replace(partial, output)
    return {"output": str(output), **result}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="渲染随附的原创 3D 演示场景")
    source.add_argument("--script", type=Path, help="你明确审阅信任的本地 bpy 脚本")
    source.add_argument("--blend", type=Path, help="你信任的本地 .blend 文件")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--audio", type=Path, help="你有权使用的音频，短于画面则补静音")
    parser.add_argument("--mute-demo", action="store_true")
    parser.add_argument("--fps", type=int, help="覆盖场景帧率；不改变关键帧帧号")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--engine", choices=("BLENDER_WORKBENCH", "BLENDER_EEVEE_NEXT", "CYCLES"))
    parser.add_argument("--max-frames", type=int, default=3000)
    parser.add_argument("--max-side", type=int, default=2560)
    parser.add_argument("--timeout", type=int, default=900, help="每个子进程最长秒数")
    args = parser.parse_args(argv)
    try:
        result = render_blender(**vars(args))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Blender 渲染失败：{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    tail = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(tail) == 2 and tail[0] == "--blender-job":
        blender_side(Path(tail[1]))
    else:
        raise SystemExit(main())
