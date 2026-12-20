#!/usr/bin/env python3
"""Native 60 fps original graphic short; no gen-image or TTS."""
import math, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
W,H,FPS,DUR=960,540,60,72
C={'ink':'#222c40','peach':'#f1c5a9','mint':'#cadfcd','turq':'#3c797b','white':'#f6ecd7','red':'#ec513e','ochre':'#e7ad58','blue':'#386eaa','navy':'#244565','track':'#ab524e','dark':'#824245'}
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'
if not Path(FONT).exists(): FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
SERIF='/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
def col(k): return C.get(k,k)
def clamp(x):return min(1,max(0,x))
def sm(x):x=clamp(x);return x*x*(3-2*x)
def mix(a,b,u): return a+(b-a)*u
@lru_cache(maxsize=40)
def ft(size,serif=False):return ImageFont.truetype(SERIF if serif else FONT,size,index=2)
def txt(d,x,y,s,size=24,fill='white',anchor='lm',serif=False):
    d.text((x,y),s,col(fill),font=ft(size,serif),anchor=anchor)
def poly(d,p,c):d.polygon(p,fill=col(c))
def ln(d,p,c,w=4):
    w=max(1,int(w));p=[tuple(q) for q in p]
    d.line(p,fill=col(c),width=w,joint='curve')
def box(d,p,c,r=0):
    (d.rounded_rectangle(p,r,fill=col(c)) if r else d.rectangle(p,fill=col(c)))
def el(d,x,y,rx,ry,c):
    d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=col(c))
def transform(pts,x,y,s,flip=1):
    return [(x+a*s*flip,y+b*s) for a,b in pts]
def track(d,t,persp=False,night=False):
    bg='#6d8c8d' if night else '#b8d5cb'
    d.rectangle((0,0,W,H),fill=bg)
    for i in range(14):
        shade=['#b4d1c6','#c0d8c8','#c8ddcc','#d0dfca','#dbdfc3','#e9dfba','#eedeb0'][min(6,i//2)]
        d.rectangle((0,i*20,W,i*20+20),fill=shade)
    # lenticular sun and parked skyline
    el(d,772,104,53,53,'#f4d192')
    for i in range(15):
        x=round((i*101-(t*12)%101))-65
        h=22+(i*29)%61
        box(d,(x,240-h,x+73,242),'#8fb5ad')
        for j in range(4): box(d,(x+12+j*13,252-h,x+17+j*13,257-h),'#b3d0c2')
    # low stand, angled fence, light mast
    poly(d,[(0,191),(333,217),(416,259),(0,259)],'#688b90')
    for k in range(4): ln(d,[(0,209+11*k),(351+15*k,231+7*k)],'#c9cbb4',2)
    box(d,(0,252,W,286),'#557978')
    ln(d,[(0,253),(W,253)],'#93aaaa',3)
    for i in range(17):
        x=(i*64-(t*20)%64)-10
        ln(d,[(x,250),(x,280)],'#bcc6a9',2)
    if not persp:
        poly(d,[(0,287),(W,286),(W,H),(0,H)],'track')
        for y in [312,363,431,522]:ln(d,[(0,y),(W,y-2)],'white',3)
        for i in range(9):
            x=(i*150-(t*200)%150)-70
            ln(d,[(x,460),(x+32,460)],'#e18d70',2)
    else:
        poly(d,[(343,274),(622,274),(W,H),(0,H)],'track')
        for b in [-400,-235,0,235,400]:
            ln(d,[(480+b*.29,276),(480+b,H)],'white',4)
        poly(d,[(0,286),(340,272),(278,319),(0,398)],'#4f7772')
        poly(d,[(616,273),(960,291),(960,398),(680,320)],'#6b8976')
        for y in [299,344,403,488]:
            k=(y-272)/(H-272); dx=135+342*k
            ln(d,[(480-dx,y),(480+dx,y)],'#e28d7b',1)
def overhead(d,t,dark=False):
    d.rectangle((0,0,W,H),fill='#9b4c4f' if dark else '#b35b57')
    for i in range(0,15):
        a=(i*48-(t*15)%48)-30
        ln(d,[(0,a),(W,a-260)],'#c27068',1)
    poly(d,[(0,128),(960,314),(960,341),(0,155)],'white')
    ln(d,[(0,466),(960,492)],'#dc8b70',3)
    ln(d,[(0,67),(960,103)],'#dc8b70',3)
def shoe(d,x,y,s,color='blue',red=False,t=0,loose=False,flip=1):
    p=transform([(-49,-9),(-37,-27),(-6,-24),(14,-17),(49,-13),(58,-3),(55,14),(-51,16),(-57,6)],x,y,s,flip)
    poly(d,p,'ink')
    p=transform([(-47,-10),(-34,-24),(-5,-21),(16,-13),(47,-10),(53,-2),(50,5),(-50,6)],x,y,s,flip)
    poly(d,p,color)
    ln(d,transform([(-51,8),(-4,8),(47,7)],x,y,s,flip),'white',3*s)
    for a in [-17,-5,7]:
        ln(d,transform([(a,-15),(a+11,-5)],x,y,s,flip),'red' if red else 'white',3*s)
    if red:
        for a in [-1,1]:
            if loose:
                pts=[(-5,-8),(-3+a*9,3),(1+a*24,14+a*4),(5+a*43,21+math.sin(t*7+a)*3)]
            else:
                pts=[(-4,-8),(-3+a*9,-22),(-4+a*18,-21),(-4+a*12,-11),(-4,-8)]
            ln(d,transform(pts,x,y,s,flip),'red',3*s)
    # Two shoe stripe identities, visible at crossing.
    for n in [0,1]: ln(d,transform([(-42+n*7,-16),(-37+n*7,-4)],x,y,s,flip),'white',2*s)
def runner(d,x,y,s,t,who='girl',speed=1,face=1,active=True,arm='run'):
    sh='blue' if who=='girl' else 'ochre'
    pants='navy' if who=='girl' else '#584d54'
    phase=t*(10.6*speed)
    sw=math.sin(phase) if active else 0
    lift=abs(math.cos(phase))*4 if active else 0
    yy=y-lift*s
    def T(p):return transform(p,x,yy,s,face)
    def seg(p,c,w):ln(d,T(p),c,s*w)
    def disk(a,b,r,c): el(d,x+a*s*face,yy+b*s,r*s,r*s,c)
    el(d,x,y+82*s,48*s,8*s,'#7f4247')
    for side in [-1,1]:
        ph=sw*side
        a=(-9*side+ph*39) if active else 10*side
        knee=(a*.68,45-11*max(0,ph)) if active else (a*.73,49)
        pt=(a,74-31*max(0,-ph)) if active else (a,75)
        seg([(-4,16),knee,pt],pants,14)
        shoe(d,x+pt[0]*s*face,yy+(pt[1]+2)*s,.4*s,'blue' if who=='girl' else 'white',who!='girl',t,False,face)
    # torso shoulders and pale sleeve accent
    lean=12 if active else 0
    poly(d,T([(-17,-33),(8+lean,-37),(23+lean,-21),(11,18),(-13,20),(-25,-4)]),sh)
    seg([(-10,-26),(-9,10)],'#e2e9d2' if who=='girl' else '#f8dca0',3)
    if arm=='reach': 
        seg([(10,-28),(33,-4),(57,-5)],sh,11);disk(57,-5,7,'peach')
    elif arm=='watch':
        seg([(12,-25),(27,-1),(43,-24)],sh,10);disk(43,-24,6,'peach')
    else:
        a=sw*24
        seg([(13+lean,-25),(17+a,-6),(38+a,-15)],sh,11);disk(38+a,-15,6,'peach')
    disk(10+lean,-51,19,'peach')
    if who=='girl':
        poly(d,T([(-5+lean,-63),(9+lean,-73),(29+lean,-61),(26+lean,-57),(12+lean,-56),(4+lean,-39),(-5+lean,-42)]),'ink')
        tail=[(-1+lean,-55),(-27+lean,-54+sw*4),(-33+lean,-43+sw*7)]
        seg(tail,'ink',9)
        disk(-3+lean,-56,4,'red')
    else:
        poly(d,T([(-8+lean,-56),(-2+lean,-68),(18+lean,-72),(29+lean,-62),(24+lean,-58),(5+lean,-57),(1+lean,-43)]),'#e1dac7')
        seg([(20+lean,-51),(30+lean,-51)],'ink',2)
    disk(22+lean,-51,2,'ink')
def watch(d,t,u,label,value,highlight=False,bg='#2c4f5d'):
    d.rectangle((0,0,W,H),fill=bg)
    for i in range(11):ln(d,[(0,92+i*56),(W,9+i*56)],'#49747b',1)
    poly(d,[(197,540),(537,540),(719,100),(573,23)],'blue')
    poly(d,[(412,540),(627,540),(755,249),(523,164)],'peach')
    box(d,(310,130,677,419),'ink',47)
    box(d,(335,151,651,395),'#c8ddce',29)
    box(d,(346,165,639,379),'#e3ecd7',23)
    ln(d,[(369,215),(616,215)],'#a2b5a8',2)
    txt(d,369,189,label,20,'ink')
    txt(d,493,285,value,78,'red' if highlight else 'ink','mm')
    if label!='目标':txt(d,495,353,'目标 04:00',18,'ink','mm')
    for i in range(3):
        el(d,606+9*i,188,2,2,'ink')
    if label=='目标' and u>.60:
        k=sm((u-.60)/.26)
        # off-hand button enters, distinct from face.
        poly(d,[(728,0),(829,0),(757,175+39*k),(708,197+47*k),(678,179+48*k),(689,154+38*k)],'peach')
        el(d,685,179+48*k,17,18,'peach')
def knots(d,u):
    overhead(d,0,True)
    # father's planted ochre pant and white shoe. Daughter's two blue sleeves.
    poly(d,[(411,0),(575,0),(530,293),(393,263)],'ochre')
    shoe(d,483,322,2.15,'white',False)
    if u<.23:
        k=sm(u/.23)
        left=(393+66*k,395-94*k); right=(620-102*k,423-124*k)
    elif u<.60:
        k=sm((u-.23)/.37)
        left=(459+90*k,301-28*k);right=(518-93*k,299-5*k)
    elif u<.82:
        k=sm((u-.60)/.22)
        left=(549-82*k,273-4*k);right=(425+113*k,294-20*k)
    else:
        k=sm((u-.82)/.18)
        left=(467-84*k,269+115*k);right=(538+143*k,274+123*k)
    if u<.80:
        for pt,div in [(left,-1),(right,1)]:
            ln(d,[(480,316),(470+div*17,304),(480+div*29,300),pt],'red',6)
    else:
        for sign in [-1,1]:
            ln(d,[(480,306),(480+sign*28,294),(480+sign*53,266),(480+sign*33,257),(480,306),(480+sign*37,328)],'red',6)
    for pt,anchor in ((left,(210,535)),(right,(785,540))):
        ln(d,[anchor,pt],'blue',58)
        el(d,*pt,23,14,'peach')
        ln(d,[(pt[0]-10,pt[1]+12),(pt[0]+7,pt[1]+7)],'#c59485',2)
def hand_taps(d,u,ending=False):
    overhead(d,0,True)
    pos=(492,300)
    basey=208 if ending else 302
    poly(d,[(0,444),(274,269),(456,267),(497,313),(138,540),(0,540)],'ochre' if ending else 'blue')
    el(d,*pos,58,23,'peach')
    # The on-screen palm is approached by the same two fingers in setup/payoff.
    centres=(.357576,.463636) if ending else (.367857,.5)
    distance=min(abs(u-a) for a in centres)
    h=20*sm(distance/.059)
    poly(d,[(960,478),(960,540),(815,540),(593,337+h),(602,282+h),(625,265+h)],'blue' if ending else 'ochre')
    el(d,572,301+h,54,27,'peach')
    ln(d,[(566,277+h),(535,280+h),(505,291+h)],'peach',17)
    ln(d,[(567,296+h),(535,304+h),(513,309+h)],'peach',19)
    if distance<.022:
        for rad in [22,43]:
            d.arc((518-rad,293-rad,518+rad,293+rad),212,340,fill=col('white'),width=3)
def crow(d,x,y,t):
    h=math.sin(t*2)*6
    for k in [0,1]:
        ln(d,[(x-15*k,y+h),(x+8-15*k,y-7+h),(x+16-15*k,y+2+h)],'ink',2)
SHOTS=[
 (0,3.8,'title'),(3.8,7.8,'set'),(7.8,10.6,'taps'),(10.6,14.3,'start'),(14.3,17.55,'run'),(17.55,19.4,'bend'),
 (19.4,21.0,'runner_watch'),(21.0,25.4,'fast'),(25.4,28.4,'lap'),(28.4,31.4,'lace'),
 (31.4,35.9,'near'),(35.9,38.6,'look'),(38.6,41.2,'brake'),(41.2,48.7,'knot'),
 (48.7,53.1,'expired'),(53.1,56.4,'taps2'),(56.4,61.7,'two'),(61.7,65.9,'line'),
 (65.9,68.4,'result'),(68.4,72,'rest')]
def shot_at(t):
    for a,b,n in SHOTS:
        if a<=t<b:return n,(t-a)/(b-a)
    return SHOTS[-1][2],1
def frame(t):
    im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
    n,u=shot_at(t)
    if n in ['title','lace','line','brake']:
        overhead(d,t,dark=n in ['lace','brake'])
        if n=='title':
            shoe(d,310,341,1.95,'blue',False);shoe(d,688,376,1.95,'white',True,t,True,-1)
            txt(d,482,196,'两 双 鞋',69,'ink','mm',True)
        elif n=='lace':
            poly(d,[(390,0),(528,0),(577,306),(404,303)],'ochre')
            shoe(d,542+64*u,346-12*math.sin(t*7),2.23,'white',True,t,True)
            # An abrupt skid follows the loose lace; no injury.
            if u>.66: ln(d,[(631,382),(657,380),(688,385)],'white',3)
        elif n=='brake':
            px=mix(402,590,sm(u/.42)); yy=330 if u<.56 else 330-10*sm((u-.56)/.4)
            shoe(d,px,yy,2,'blue',False,t,False,(-1 if u>.55 else 1))
            if u<.45:
                for j in range(4): ln(d,[(px-111-j*22,yy+11+j*6),(px-131-j*28,yy+13+j*6)],'white',2)
            shoe(d,279,367,1.4,'white',True,t,True,1)
        else:
            x=mix(208,764,sm(u));s=1.4
            # Painted line is behind both feet, never over them.
            ln(d,[(612,90),(615,535)],'white',16)
            for k in [0,1]:
                y=293+k*91; xk=x-math.sin(t*8+k)*26
                shoe(d,xk,y,s,('blue','white')[k],bool(k),t,False)
    elif n=='set':watch(d,t,u,'目标','04:00')
    elif n=='runner_watch':watch(d,t,u,'用时','02:06')
    elif n=='expired':watch(d,t,u,'用时',('03:59','04:00','04:01')[min(2,int(3*u))],u>.36,'#5f6b5a')
    elif n=='result':watch(d,t,u,'本次','04:08',False,'#6e8269')
    elif n in ('taps','taps2'):hand_taps(d,u,n=='taps2')
    elif n=='knot':knots(d,u)
    elif n=='rest':
        track(d,0,True)
        # Side by side sat on low track ledge; shoes now share the same line.
        box(d,(0,416,W,540),'#779382')
        poly(d,[(113,420),(294,381),(690,382),(851,420)],'#9c8b74')
        for x,colour,pant,is_dad in [(397,'blue','navy',False),(548,'ochre','#584d54',True)]:
            box(d,(x-49,337,x+53,399),colour,19)
            el(d,x,310,30,33,'peach');el(d,x-1,289,26,15,'#e1dac7' if is_dad else 'ink')
            if not is_dad: ln(d,[(x-22,298),(x-43,315)],'ink',7)
            ln(d,[(x-20,385),(x-39,414),(x-45,441)],pant,19)
            ln(d,[(x+22,385),(x+35,418),(x+36,449)],pant,19)
            for off in [-43,37]: shoe(d,x+off,450+(5 if off>0 else 0),.65,'white' if is_dad else 'blue',is_dad,t,False)
            for off in [-1,1]:
                ln(d,[(x+34*off,351),(x+40*off,377),(x+14*off,394)],colour,15)
                el(d,x+14*off,393,10,8,'peach')
        crow(d,224,122,t);crow(d,267,128,t)
    else:
        track(d,t if n in ('run','fast','lap','two') else t*.13,persp=n in ('start','bend','near'))
        if n=='start':
            runner(d,335+110*u,356,1.35,t,'girl',1,1,u>.22)
            runner(d,626+32*u,360,1.31,t,'dad',.66,1,u>.47)
        elif n=='run':
            runner(d,424+143*u,360,1.62,t,'girl',1.22)
            runner(d,235-57*u,325,.86,t,'dad',.62)
        elif n=='bend':
            runner(d,337+160*u,327,1.12-.26*u,t,'girl',1.12)
            ln(d,[(384,293),(640,291)],'white',6)
        elif n=='fast':
            runner(d,530,345,1.81,t,'girl',1.25)
            for j in range(6):
                x=110*((j+1)%5) - (t*(155+12*j))%300 + 110
                ln(d,[(x,325+j*19),(x+33,325+j*19)],'#e59178',2)
        elif n=='lap':
            runner(d,301+442*u,345,1.39,t,'girl',1.13)
            txt(d,225,274,'第二圈',25,'white')
        elif n=='near':
            runner(d,660,345,1.32,t,'dad',.5,1,u<.34, 'reach' if u>.34 else 'run')
            runner(d,285+157*u,370,1.42,t,'girl',1.0)
            ln(d,[(744,304),(941,486)],'white',12)
        elif n=='look':
            # close-up agency: she looks past the line and then back to the man.
            runner(d,475,414,3.9,u,'girl',1,(-1 if u>.44 else 1),False,'watch')
        elif n=='two':
            runner(d,346+119*u,344,1.4,t,'girl',.60)
            runner(d,476+119*u,353,1.43,t,'dad',.60)
    # Ten-pixel edge soft strips shared by all shots; no mark/credit text.
    box(d,(0,0,W,5),'ink');box(d,(0,H-6,W,H),'ink')
    return im
if __name__=='__main__':
    if sys.argv[1:2]==['sheet']:
        a=Image.new('RGB',(960,162*5),'#282a32')
        for i,(t,e,n) in enumerate(SHOTS):
            f=frame(t+(e-t)*.49).resize((240,135),Image.Resampling.LANCZOS)
            x=i%4*240; y=i//4*162
            a.paste(f,(x,y));txt(ImageDraw.Draw(a),x+11,y+146,f'{t:g}s  {n}',13)
        a.save('contact.jpg',quality=91)
    else:
        p=subprocess.Popen(['ffmpeg','-nostdin','-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','-','-c:v','libx264','-preset','fast','-crf','20','-maxrate','1700k','-bufsize','2900k','-threads','4','-pix_fmt','yuv420p','-map_metadata','-1','-movflags','+faststart','picture-master.mp4'],stdin=subprocess.PIPE)
        for i in range(DUR*FPS):
            p.stdin.write(frame(i/FPS).tobytes())
        p.stdin.close();raise SystemExit(p.wait())
