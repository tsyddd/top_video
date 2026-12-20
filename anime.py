"""Mode B: generate an original script and selected reference frames."""
import argparse
import base64
import io
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler

from PIL import Image
from workflow import MODEL, SCRIPT, dump, read, write

BASE = "https://api3.mcben.top/v1/"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def post(endpoint, **fields):
    key = os.environ.get("MCBEN_API_KEY")
    if not key:
        raise ValueError("Set MCBEN_API_KEY")
    req = Request(BASE + endpoint, dump(dict(model=MODEL, **fields)).encode(),
                  {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with build_opener(NoRedirect).open(req, timeout=300) as res:
            result = json.load(res)
    except HTTPError as exc:
        raise ValueError(f"{endpoint} HTTP {exc.code}") from None
    except (URLError, TimeoutError):
        raise ValueError(f"{endpoint} connection failed") from None
    actual = result.get("model")
    if actual != MODEL and not (actual or "").startswith(MODEL + "-"):
        raise ValueError("Missing or mismatched model")
    return result


def script(brief):
    result = post("responses", store=False, input=brief,
                  instructions="用中文写原创动画短片剧本。逐场 visual 写清人物固定造型、动作、环境、景别和光色。audio 只写环境音效。按给定时长分配整数秒。",
                  text={"format": dict(type="json_schema", name="script", strict=True, schema=SCRIPT)})
    if result.get("status") != "completed":
        raise ValueError("Incomplete script")
    return json.loads("".join(c["text"] for o in result["output"] if o["type"] == "message"
                              for c in o["content"] if c["type"] == "output_text"))


def frame(doc, index):
    prompt = ("原创二维手绘动漫电影，横版16:9，单幅画面，无字无水印。保持角色服装和场景一致。"
              f"只画第{index}场开头。全片视觉参考：" + dump([s["visual"] for s in doc["scenes"]]))
    result = post("responses", store=False, input=prompt,
                  tools=[{"type": "image_generation"}], tool_choice="required")
    for item in result.get("output", []):
        if item.get("type") == "image_generation_call" and item.get("result"):
            return base64.b64decode(item["result"], validate=True)
    raise ValueError("Astra returned no image_generation_call result")


def run(brief, out, frames):
    path = out / "script.json"
    if path.exists():
        if read(out / "brief.json") != brief:
            raise ValueError("Use a new output directory for a different brief")
        doc = read(path)
    else:
        doc = script(brief)
    scenes = doc["scenes"]
    if not scenes or any(s["duration_seconds"] <= 0 or not s["visual"].strip() for s in scenes) or sum(
            s["duration_seconds"] for s in scenes) != doc["duration_seconds"]:
        raise ValueError("Invalid scene data")
    if not path.exists():
        write(out / "brief.json", brief)
        write(path, doc)
    print(path, flush=True)
    for i in range(1, min(frames, len(scenes)) + 1):
        target = out / f"frame-{i:03}.png"
        if not target.exists():
            with Image.open(io.BytesIO(frame(doc, i))) as im:
                im.save(target.with_suffix(".tmp"), format="PNG")
            target.with_suffix(".tmp").replace(target)
        print(target, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brief", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--frames", type=int, default=1)
    args = parser.parse_args()
    try:
        run(args.brief, args.out, args.frames)
    except (ValueError, KeyError, OSError, IndexError) as error:
        parser.exit(1, str(error) + "\n")

