import json,math,subprocess,wave,sys
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfilt
root=Path(__file__).resolve().parent
SR=48000; DUR=144; n=SR*DUR
P=json.loads((root/'music-plan.json').read_text())
rng=np.random.default_rng(112)
def decode(f):
    x=subprocess.run(['ffmpeg','-v','error','-i',str(root/f),'-vn','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
    a=np.frombuffer(x,dtype='<f4').reshape(-1,2)
    gain=np.power(10.,(-23.8-20*np.log10(np.sqrt(np.mean(a*a))))/20)
    return a*gain.astype('float32')
sources={c['file']:decode(c['file']) for c in P['cues']}
def track(cues,total=DUR):
    a=np.zeros((round(total*SR),2),dtype=np.float32)
    for c in cues:
        start=round(c['start']*SR);end=round(c['end']*SR);offset=round(c['offset']*SR)
        x=sources[c['file']][offset:offset+(end-start)].copy()
        assert len(x)==end-start
        for p,rev in [('fade_in',False),('fade_out',True)]:
            m=round(c.get(p,0)*SR)
            if m:
                f=np.linspace(0,math.pi/2,m,endpoint=True,dtype=np.float32)
                if rev: x[-m:]*=np.cos(f)[:,None]
                else: x[:m]*=np.sin(f)[:,None]
        a[start:end]+=x*np.power(10.,c['gain_db']/20)
    return a
def filter_noise(k,lo,hi):
    w=rng.normal(0,1,k).astype(np.float32)
    q=sosfilt(butter(2,[lo,hi],fs=SR,btype='bandpass',output='sos'),w).astype(np.float32)
    return q/(np.std(q)+1e-12)
def add(signal,at,amp,pan=.0):
    i=round(at*SR);m=min(n-i,len(signal)); signal=signal[:m]
    foley[i:i+m,0]+=signal*amp*math.sqrt((1-pan)/2)
    foley[i:i+m,1]+=signal*amp*math.sqrt((1+pan)/2)
def time(s):return np.arange(round(s*SR),dtype=np.float32)/SR
def step(at,amp,pan):
    tt=time(.26);env=(1-np.exp(-tt*330))*np.exp(-tt*14)
    thk=np.sin(tt*math.tau*(83-80*tt))*.57
    add((filter_noise(len(tt),68,650)*.30+filter_noise(len(tt),680,2700)*.12+thk)*env,at,amp,pan)
def stick(at,amp,pan):
    tt=time(.26)
    h=np.sin(tt*math.tau*220)*np.exp(-tt*29)*.27 + np.sin(tt*math.tau*593)*np.exp(-tt*36)*.35
    add(h+filter_noise(len(tt),350,2800)*np.exp(-tt*70)*.22,at,amp,pan)
def paper(at,amp,pan):
    tt=time(.6);env=np.exp(-tt*6)*(1-np.exp(-tt*98))
    add((filter_noise(len(tt),650,6100)*.48+filter_noise(len(tt),160,1200)*.25)*env,at,amp,pan)
def coin_sound(at,amp,pan):
    tt=time(.6)
    y=sum(g*np.sin(tt*math.tau*f)*np.exp(-tt*decay) for f,g,decay in [(850,.22,18),(1382,.3,14),(2100,.2,21),(3164,.09,28)])
    add(y,at,amp,pan)
foley=np.zeros((n,2),np.float32)
t=time(DUR)
for ch in range(2):
    foley[:,ch]=.0013*filter_noise(n,95,490)*(1+.23*np.sin(t*.8+ch*1.58))
    foley[:,ch]+=.0006*filter_noise(n,450,880)
for at,p in [(10.97,.37),(12.02,.49),(53.27,-.21),(55.10,-.19),(70.15,-.22),(72.0,.15),(75.3,.0),(96.2,.15),(119.03,.35),(131.42,.45),(133.15,.29)]:
    paper(at,.027 if at in (12.02,133.15) else .014,p)
for at in (7.78,8.37,113.62,114.2,124.04,124.40):
    stick(at,.040 if at>124 else .023,.37)
for a,b,period,pan1,pan2 in [(6.8,10.9,.59,.10,.54),(16.25,21.7,.6,.66,.12),(57.4,62.7,.56,.09,.68),(80.15,85.9,.37,-.26,.55),(103,106.45,.61,.37,.65),(107.2,111.6,.64,.45,-.21),(112.2,116.6,.76,.61,.20)]:
    for i,at in enumerate(np.arange(a,b,period)):step(float(at),.018+rng.random()*.012,float(np.interp(at,[a,b],[pan1,pan2])))
step(70.21,.041,-.2);coin_sound(96.52,.046,.08)
def wav(f,x):
    assert np.max(np.abs(x))<.99
    with wave.open(str(root/f),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes())
music=track(P['cues'])
wav('music-stem.wav',music)
wav('foley-stem.wav',foley)
wav('mix.wav',music+foley)
a,b=64,81.5
alt=dict(P['cues'][0]);alt.update(end=83,fade_out=0)
altwav=track([alt],total=83)
segments=[]
for ss in [music[int(a*SR):int(b*SR)],altwav[int(a*SR):int(b*SR)],None]:
    f=foley[int(a*SR):int(b*SR)].copy()
    if ss is not None:f+=ss
    f[:round(SR*.09)]*=np.linspace(0,1,round(SR*.09))[:,None]
    f[-round(SR*.13):]*=np.linspace(1,0,round(SR*.13))[:,None];segments.append(f)
wav('audition-mix.wav',np.concatenate(segments))
print('programme peak dBFS',float(20*np.log10(np.max(np.abs(music+foley)))))
