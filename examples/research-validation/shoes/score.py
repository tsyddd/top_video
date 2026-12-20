#!/usr/bin/env python3
"""Assemble composition-linked cues and synchronized scene Foley; never synthesize BGM."""
from pathlib import Path
import json, os, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfilt
SR=48000
DURATION=72
G=Path('gentle-guitar.ogg')
P=Path('gentle-piano.ogg')
SOURCE='https://peritune.com/blog/2018/04/24/gentle_theme/'
LICENSE='https://creativecommons.org/licenses/by/4.0/'
rng=np.random.default_rng(691)
def sec(x):return int(round(x*SR))
def src(p,t,d):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-ss',str(t),'-i',str(p),'-t',str(d),'-ac','2','-ar',str(SR),'-f','f32le','-']),'<f4').reshape(-1,2).copy()
def clip(x,a,b):return np.maximum(a,np.minimum(b,x))
def write(path,a):
    with wave.open(str(path),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR)
        w.writeframes(np.round(clip(a,-.999,.999)*32767).astype('<i2').tobytes())
def save(path,a):Path(path).write_text(json.dumps(a,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def db(d):return 10**(d/20)
def plan_beat(ident,start,end,goal,action,outcome,cause,knowledge_in,learns,because,evidence):
    return locals()|{'id':ident,'knowledge_evidence':evidence}
beats=[
 plan_beat('target',0,10.6,'女儿想跑进四分钟，和父亲一起起跑。','同一条线旁露出两双鞋，父亲鞋的红鞋带已松；女儿腕表设为04:00，父女以两指拍掌。','四分钟目标与两人的暗号被建立，父女即将起跑。',[],[],['target04','tap_signal','loose_lace'],'设定目标才让后面的等待有可见代价。',{'target04':'腕表写目标04:00','tap_signal':'父亲敲女儿掌心两下','loose_lace':'白鞋红鞋带两根长尾从鞋上垂落；此信息先给观众'}),
 plan_beat('chase',10.6,28.4,'女儿维持冲刺节奏，父亲按自己的速度跑。','女孩在第二圈越拉越快；分切跑步动作、弯道和02:06的时间。','父亲一圈变慢，女儿两圈赶上他，离终点很近。',['target'],['target04'],['lead_gap'],'目标令她提速，但每人可以各按自己的配速。',{'lead_gap':'两人同框后镜头独留女儿，第二圈又追上'}) ,
 plan_beat('obstacle',28.4,38.6,'女儿先想过线，父亲想继续但鞋带松到脚下。','红鞋带向足尖晃动，白鞋刹住；终点同框，女儿扭头看父亲。','父亲停在终点前，女儿发现若不等他就能先过线。',['chase'],['lead_gap'],['dad_stopped'],'父亲停步是先露出的鞋带造成的，不是新插入的障碍。',{'dad_stopped':'白鞋掠过的鞋带下垂，父亲身体前探手伸开后停止，女儿回看'}) ,
 plan_beat('choice',38.6,48.7,'在创个人纪录与回去陪父亲之间选择。','蓝鞋先向线前冲，再刹停掉头；女儿蓝袖双手接住红鞋带，交叉拉紧再离开。','父亲能继续跑，女儿用掉了抢在四分钟前过线的时间。',['target','obstacle'],['target04','dad_stopped'],['knotted'],'她看见红鞋已经停下，因此主动改变方向，而不是被拦住。',{'knotted':'特写中两条长尾交叉，形成收紧的两道短环'}) ,
 plan_beat('finish',48.7,72,'两人一起完成最后几步。','腕表跨过04:00；女儿回拍掌心两下，父女并跑，鞋一起越过白线。','腕表记录04:08，没有跑进四分钟；两人却一起到了终点。',['target','choice'],['target04','tap_signal','knotted'],['finished_together'],'回头已发生，纪录无法拿回，但扎好的鞋和回应的暗号让父女重新起步。',{'finished_together':'两双鞋从白线同一侧越过，紧接04:08和并坐镜头'})]
for v in beats:
    for k in ('ident','evidence'):v.pop(k,None)
save('story.json',{'title':'两双鞋','origin':'original_contemporary_fiction','duration_seconds':72,'initial_knowledge':[],
 'beats':beats,'payoffs':[
  {'setup':'target','payoff':'choice','clue':'第一镜白鞋拖着两根红鞋带尾。','reinterpretation':'它既能区分父女，也真实造成父亲必须停步；后来同色鞋带被系好。'},
  {'setup':'target','payoff':'finish','clue':'父亲敲女儿掌心两下才起跑。','reinterpretation':'早先暗号是出发，后来女儿用同一暗号等父亲，选择一起完赛。'}],
 'turn':{'beat':'choice','choice':'不越线，回去系父亲鞋带。','consequence':'腕表超了四分钟，但父亲重新下场与她一起越线。'}})
def window(b,a,z,k,r):return dict(beat=b,start=a,end=z,kind=k,reason=r)
wins=[window('target',0,10.6,'music','吉他先把步频和出发动机提起来，掌声浮在音乐上方。'),
      window('chase',10.6,28.4,'music','同一支拨弦的脉冲跨过两次时间跳接，不把每切镜都做成重击。'),
      window('obstacle',28.4,38.6,'music','仍用吉他跟着她主观的计时，轻退让鞋带与鞋底擦响。'),
      window('choice',38.6,39.25,'quiet','只留滑步擦声与一次呼吸；这是掉头前的0.65秒，不是跳过配乐。'),
      window('choice',39.25,48.7,'music','同一主题从吉他换为钢琴，不换电影；让选择之后的身体动作松下来。'),
      window('finish',48.7,72,'music','钢琴跨过超时、再拍手与并跑，白线后短尾淡出，不把超时做成悲剧。')]
save('music-plan.json',{'duration_seconds':72,'windows':wins,'cues':[
 {'file':str(G),'offset':.20,'start':0,'end':38.6,'role':'score','gain_db':-7.2,'source_url':SOURCE,'license_url':LICENSE,'title':'Gentle Theme Guitar'},
 {'file':str(P),'offset':38.66,'start':39.25,'end':72,'role':'score','gain_db':-2.8,'source_url':SOURCE,'license_url':LICENSE,'title':'Gentle Theme Piano'},
 {'file':'foley-stem.wav','offset':0,'start':0,'end':72,'role':'foley','gain_db':0}],
 'audition':{'same_picture':[34.5,49.5],'A':'同主题吉他转钢琴（采用）','B':'全程吉他同主题（反证：和A有相同空拍、镜头、起伏时间）','none':'同帧同音效，无配乐','reason':'比较同一个主题的音色切换是否让掉头/转变更明确，不比较哪首更流行。','listening':'本地机器信号核验；尚未经听众试听，不冒称听过。'}})
def cue(x,file,a,b,ofs,gain,fi,fo,dip=()):
    n=sec(b)-sec(a); s=src(file,ofs,n/SR)
    q=min(n,len(s))
    s=s[:q]; ramp=np.ones(q,np.float32)*db(gain)
    nf=min(len(s),sec(fi)); no=min(len(s),sec(fo))
    if nf:ramp[:nf]*=np.linspace(.1,1,nf)
    if no:ramp[-no:]*=np.linspace(1,0,no)
    ts=np.arange(q)/SR+a
    for when,half,amt in dip: ramp*=1-amt*np.maximum(0,1-abs(ts-when)/half)
    x[sec(a):sec(a)+q]+=s*ramp[:,None]
def dip(w,half,amt):return (w,half,amt)
M=np.zeros((sec(DURATION),2),np.float32)
cue(M,G,0,38.6,.20,-7.2,.035,.27,
    [dip(8.83,.20,.27),dip(9.20,.20,.27),dip(31.2,1.0,.30),dip(36.8,1.1,.22)])
cue(M,P,39.25,72,38.66,-2.8,.06,.86,[dip(54.28,.20,.36),dip(54.63,.22,.36),dip(64.95,.22,.30)])
alt=M.copy()
alt[sec(39.25):]=0
cue(alt,G,39.25,72,38.75,-7.3,.06,.86,[dip(54.28,.20,.36),dip(54.63,.22,.36),dip(64.95,.22,.30)])
# A/B excerpts independently match the after-turn short-window RMS to 0.1 dB.
a=M[sec(39.25):sec(49.5)]
b=alt[sec(39.25):sec(49.5)]
alt[sec(39.25):]*=np.sqrt(np.mean(a*a)/np.mean(b*b))
f=np.zeros((sec(DURATION),2),np.float32)
def filt(x,lo,hi):return sosfilt(butter(2,[lo,hi],fs=SR,btype='bandpass',output='sos'),x)
# Low ambient air floor without making it stand in for music.
for ch in (0,1):
    f[:,ch]=.022*filt(rng.normal(0,1,sec(DURATION)),200,790)
def noise(at,du,amp,lo,hi,dec,p=0,sine=None):
    n=sec(du); ts=np.arange(n)/SR
    x=filt(rng.normal(0,1,n),lo,hi)
    x=x/(np.sqrt(np.mean(x*x))+1e-9)
    if sine:
        x=.48*x+.52*np.sin(2*np.pi*(sine*ts-23*ts*ts))
    x*=amp*np.exp(-ts*dec)*np.minimum(1,ts*.11*SR)
    i=sec(at); N=min(n,len(f)-i)
    f[i:i+N]+=x[:N,None]*[np.sqrt((1-p)/2),np.sqrt((1+p)/2)]
for at in [8.83,9.20,54.28,54.63]:
    noise(at,.13,.11,360,1520,43,-.13,235)
for a,z,dt,amp,pan in [(11.01,19.38,.32,.067,-.07),(21.07,28.3,.302,.08,.12),(31.52,35.8,.31,.068,-.18),(56.48,61.65,.45,.078,-.24),(56.69,61.68,.45,.067,.28)]:
    for i,at in enumerate(np.arange(a,z,dt)):
        noise(float(at),.15,amp*(1-.11*(i%2)),135,1600,39,pan,91)
for at,amp in [(29.6,.05),(30.85,.09),(38.69,.17),(39.11,.035),(64.94,.115),(65.26,.095)]:
    noise(at,.27,amp,370,3400,18)
for at in [42.8,44,45.96,47.02]:
    noise(at,.26,.043,570,4300,23,.2)
noise(50.32,.14,.104,410,2200,52,0,1040)
for at,amp in [(69.65,.024),(70.17,.020)]:
    noise(at,.46,amp,1240,2990,10,-.39,1720)
peak=max(abs(M+f).max(),abs(alt+f).max())
overall=min(1,.88/peak)
write('music-stem.wav',M*overall);write('foley-stem.wav',f*overall)
write('full-mix.wav',(M+f)*overall);write('alt-mix.wav',(alt+f)*overall)
print('master_peak',20*np.log10(abs((M+f)*overall).max()))
