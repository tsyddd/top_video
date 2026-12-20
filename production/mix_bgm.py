#!/usr/bin/env python3
"""Build a soundtrack using an explicitly licensed local recording and original synth SFX."""
import argparse
from array import array
import json
import math
from pathlib import Path
import subprocess
import sys
import wave

RATE=44100

def valid(value,low,high):
    if type(value) not in (float,int) or not low<=value<=high:
        raise ValueError(f"invalid value {value!r}; expected {low}..{high}")
    return float(value)

def mix(source, output, spec):
    duration=valid(spec["duration_seconds"],1,600)
    samples=round(duration*RATE)
    master=array("f",[0.0])*(2*samples)
    for c in spec["music_cues"]:
        start=valid(c["start"],0,duration); length=valid(c["duration"],.1,duration-start)
        offset=valid(c["source_offset"],0,3600); gain=valid(c["gain"],0,1)
        fadein=valid(c.get("fade_in",0),0,length);fadeout=valid(c.get("fade_out",0),0,length)
        # Read only the needed portion; use local FFmpeg, never URL input.
        args=["ffmpeg","-v","error","-nostdin","-ss",str(offset),"-i",str(source.absolute()),
              "-t",str(length),"-f","f32le","-ar",str(RATE),"-ac","2","-"]
        track=array("f");track.frombytes(subprocess.run(args,check=True,capture_output=True).stdout)
        if sys.byteorder=="big": track.byteswap()
        n=min(round(length*RATE),len(track)//2)
        if n/RATE < length-.1: raise ValueError("music cue extends beyond source duration")
        o=round(start*RATE)
        for k in range(min(n,samples-o)):
            t=k/RATE
            g=gain*min(1.0,t/fadein if fadein else 1.0,(length-t)/fadeout if fadeout else 1.0)
            master[2*(o+k)]+=track[2*k]*g
            master[2*(o+k)+1]+=track[2*k+1]*g
    for c in spec.get("effects",[]):
        start=valid(c["at"],0,duration); length=valid(c["duration"],.02,duration-start); gain=valid(c["gain"],0,.35)
        f1=valid(c["from_hz"],25,8000); f2=valid(c["to_hz"],25,8000)
        pan=valid(c.get("pan",0),-1,1)
        o=round(start*RATE)
        for k in range(min(round(length*RATE),samples-o)):
            t=k/RATE; phi=2*math.pi*(f1*t+(f2-f1)*t*t/(2*length))
            env=min(1,t/.011)*(1-t/length)**2.2
            v=gain*env*(math.sin(phi)+.14*math.sin(2*phi))
            master[2*(o+k)]+=v*(1-pan*.55)
            master[2*(o+k)+1]+=v*(1+pan*.55)
    peak=max(abs(x) for x in master)
    factor=min(1,.89/max(peak,1e-8))
    result=array("h",(round(x*factor*32767) for x in master))
    if sys.byteorder=="big": result.byteswap()
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=output.with_suffix(".tmp.wav")
    with wave.open(str(tmp),"wb") as w:
        w.setparams((2,2,RATE,0,"NONE","NONE"))
        w.writeframes(result.tobytes())
    if output.exists() and output.is_symlink(): raise ValueError("refuse symlink output")
    tmp.replace(output)
    return {"length":duration,"music_sections":len(spec["music_cues"]),"original_sfx":len(spec.get("effects",[])),"linear_peak":round(peak*factor,3)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audio",type=Path,required=True)
    p.add_argument("--spec",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if not a.audio.is_file() or a.output.suffix.lower()!=".wav":
        p.error("local audio file and .wav output required")
    obj=json.loads(a.spec.read_text(encoding="utf-8"))
    attribution=obj.get("attribution",{})
    if not all(attribution.get(k) for k in ("title","artist","source_url","license_url","changes")):
        p.error("music use must include title, artist, source, license and change notes")
    print(json.dumps(mix(a.audio,a.output,obj)))
