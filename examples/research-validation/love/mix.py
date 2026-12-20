import json, math, subprocess
from pathlib import Path
import numpy as np
S=48000
T=144
F=T*S
music_plan={
 "duration_seconds":T,
 "windows":[
  dict(beat='b01',start=0,end=13,kind='music',reason='以可辨分解和弦把钢琴、画稿建立成共同生活；不是任意暖色铺垫。'),
  dict(beat='b02',start=13,end=27,kind='music',reason='学费压来但延续原乐句；账单改变目标，没有另起悲情主题。'),
  dict(beat='b03',start=27,end=47,kind='music',reason='有秩序的钢琴分解和弦维持“两个计划都奏效”的表面稳定；钱币音留在前面。'),
  dict(beat='b04',start=47,end=66,kind='music',reason='音量收一些，引导听水盆、门和布，不用悬疑重击把角色变成反派。'),
  dict(beat='b05',start=66,end=76.50,kind='music',reason='沿用同一音色，逐渐退出，让结和五点成为证据。'),
  dict(beat='b05',start=76.50,end=78.0,kind='quiet',reason='“熨斗”一词露馅后让室内底声独立 1.5 秒；下一镜一声铁器贴桌，连接回忆。'),
  dict(beat='b06',start=78,end=92,kind='music',reason='同位钢琴家的小调前奏以等距分解音型转换成计件劳动；观众改读前半段的日常节奏。'),
  dict(beat='b07',start=92,end=115,kind='music',reason='不重复用突响制造反转；同一劳动音型跨越楼层，压低以突出吊篮响和同一条蓝线。'),
  dict(beat='b08',start=115,end=144,kind='music',reason='回到开场同一 C 大调前奏的尾句，用真正收束的和弦承托共同练习，不替角色发表感言。')
 ],
 "cues":[
  dict(file='media/bach.ogg',start=0,end=76.50,offset=1.43,role='score',gain_db=11.8,fade_in=.05,fade_out=1.12,ride=[[0,0],[40,0],[47,-2.8],[66,-1.6],[74.6,-3.2],[76.50,-4.2]]),
  dict(file='media/bach2.ogg',start=78.0,end=114.35,offset=.43,role='score',gain_db=4.4,fade_in=.18,fade_out=1.1,ride=[[78,-3],[80,0],[84.5,-1],[86,-4.2],[99,-2.1],[107,-5],[113.2,-3]]),
  dict(file='media/bach.ogg',start=113.15,end=144,offset=131.9,role='score',gain_db=12,fade_in=1.18,fade_out=.90,ride=[[113.15,0],[121,0],[132,.8],[142,0]])
 ],
 "quiet_not_silent_room_tone":True,
 "authority":"已署名/授权声明单列文本；轨道度量不代替试听"
}
def dec(path):
 return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(path),'-ar',str(S),'-ac','2','-f','f32le','-'],check=True,capture_output=True).stdout,dtype='<f4').reshape(-1,2)
def time_env(a,b):
 return np.arange(round((b-a)*S),dtype=np.float32)/S
def envelope(t,d,i,o):
 return np.sin(.5*np.pi*np.minimum(1,t/max(i,.0001)))**.85*np.sin(.5*np.pi*np.minimum(1,(d-t)/max(o,.0001)))**.85
cache={}
def render_cues(cues,duration=T):
 result=np.zeros((round(duration*S),2),np.float32)
 for c in cues:
  src=c['file']; x=cache[src] if src in cache else cache.setdefault(src,dec(src))
  a,b,o=c['start'],c['end'],c['offset']
  i,j,k=round(a*S),round(b*S),round(o*S)
  y=x[k:k+j-i]; assert len(y)==j-i,(src,len(y),j-i)
  t=time_env(a,b)
  g=c['gain_db']
  if 'ride' in c:
   xp,fp=np.asarray(c['ride']).T
   g=g+np.interp(t+a,xp,fp)
  result[i:j]+=y*(10**(g/20)*envelope(t,b-a,c['fade_in'],c['fade_out']))[:,None]
 return result
rng=np.random.default_rng(442)
def add_effect(arr,t,sec,gain,freqs=(),noise=0,pan=.0,attack=.003,decay=5,swish=False):
 i=round(t*S); n=min(round(sec*S),len(arr)-i)
 if n<2:return
 ts=np.arange(n,dtype=np.float32)/S
 z=np.zeros(n,dtype=np.float32)
 for freq,g in freqs:
  z+=g*np.sin(2*np.pi*(freq*ts-(100*ts*ts if swish else 0)))
 if noise:
  y=rng.standard_normal(n).astype(np.float32)
  if not swish:
   y=(y+np.roll(y,1)+np.roll(y,3))*.5
  z+=noise*y
 e=np.minimum(1,ts/attack)*np.exp(-ts*decay/sec)
 arr[i:i+n]+=np.stack([z*(1-pan*.5),z*(1+pan*.5)],axis=1)*e[:,None]*gain
def foley():
 f=np.zeros((F,2),np.float32)
 # Continuous quiet air is never counted towards music coverage.
 for i in range(3):
  rough=rng.standard_normal(math.ceil(F/69)).astype(np.float32)
  t=np.arange(F)/69
  f[:,0]+=np.interp(t,np.arange(len(rough)),rough)*.00076
  f[:,1]+=np.interp(t+.7,np.arange(len(rough)),rough)*.00072
 for t,p in [(14.7,-.3),(16.4,-.2),(29.2,-.2),(29.39,-.13),(29.56,-.12),(36.4,.25),(36.54,.21),(36.7,.20),(36.9,.14),(117.6,.1)]:
  add_effect(f,t,.26,.121,[(962,.42),(1194,.31),(2504,.14)],.06,p,decay=7)
 for t,p in [(19.5,-.52),(20.1,.41),(20.6,-.28),(21.0,.38),(21.63,-.2),(22.4,.4),(23.,-.3),(23.9,.55),(53.7,.5),(54.5,.4),(55.35,.1)]:
  add_effect(f,t,.26,.074,[(80,.61),(151,.32)],.32,p,decay=11)
 for t,p in [(1.9,-.2),(11.8,.28),(14.0,-.1),(18.6,.3),(61.8,-.1),(74.55,.15),(77.6,.3),(83.2,-.05),(96.0,.25),(98.1,.2),(109.45,-.05),(116.9,-.12),(127.3,-.2)]:
  add_effect(f,t,.5,.073,[(108,.14),(190,.15)],.73,p,.07,decay=5,swish=True)
 for t in (47.4,48.0,49.0,50.1,50.8):
  add_effect(f,t,.58,.040,[(520,.35),(900,.14)],.59,.35,.055,swish=True)
 for t in (52.92,53.08,55.14):
  add_effect(f,t,.43,.09,[(124,.7),(198,.18),(311,.22)],.26,.49,.009)
 for t in (78.1,80.73,82.75):
  add_effect(f,t,.56,.19,[(176,.46),(310,.34),(1515,.24)],.23,-.08,.004,decay=8)
 for t in (100.7,102.1,104.8,106.5,108.15,110.47,111.63):
  add_effect(f,t,.84,.11,[(104,.61),(192,.12),(367,.17)],.28,.23,.012,decay=4)
 for t in (126.2,131.95,132.4,134.6,137.1,139.0,141.08):
  add_effect(f,t,.23,.034,[(233,.40),(388,.24)],.22,-.15,.004,decay=7)
 return f
def lim(a):
 return .80*np.tanh(a/.80)
def write(path,x):
 subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(S),'-ac','2','-i','-','-map_metadata','-1','-c:a','pcm_s24le',str(path)],input=x.astype('<f4',copy=False).tobytes(),check=True)
if __name__=='__main__':
 import sys
 m=render_cues(music_plan['cues'])
 f=foley()
 if '--audition-only' not in sys.argv:
  write('music-only.wav',m); write('foley-only.wav',f); write('mix.wav',lim(f+m))
  Path('music-plan.json').write_text(json.dumps(music_plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 # Audition: same 68--89s picture and FOLEY, same planned pause. A shifts
 # minor at the cut to real work. B repeats opening major without changing picture.
 x,z=68,89
 mu=m[x*S:z*S]; fo=f[x*S:z*S]
 a0=max(0,76.5-x); b0=78-x
 alt=mu.copy()  # Identical start, level rides and intentional pause.
 zz=z-78
 # Hold familiar texture while matching A music RMS over the comparison window.
 after=dec('media/bach.ogg')[90*S:(90+zz)*S]*envelope(time_env(0,zz),zz,.19,.08)[:,None]
 a=mu[round(b0*S):].astype(np.float64)
 gain=np.sqrt(np.mean(a*a)/max(np.mean(after*after),.0000001))
 alt[round(b0*S):]=after*gain
 for name,data in [('a',lim(fo+mu)),('b',lim(fo+alt)),('none',lim(fo))]:
  write('audition-'+name+'.wav',data)
 print('peak dbfs',round(20*np.log10(np.max(np.abs(lim(f+m)))),2))
