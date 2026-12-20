import collections, functools, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageChops
import numpy as np
W,H,FPS,T=960,540,24,144
INK='#202426'; DARK='#30292a'; PAPER='#e9d7b5'; CREAM='#f8eacf'; ECRU='#c6ac87'; JADE='#3b7268'; JADE2='#61948a'; BLUE='#2e494f'; AMBER='#ca8460'; RED='#a04942'; GOLD='#eac26c'; SKIN='#dfac80'; THREAD='#325569'; SMOKE='#e0c7a3'
TAB=[(0,'piano'),(6,'room'),(13,'fee'),(19,'depart'),(27,'pay_d'),(34,'pay_j'),(41,'elapsed'),(47,'wash'),(53,'door'),(59,'bandage'),(66,'joe'),(72,'slip'),(78,'iron'),(86,'delia'),(92,'turn'),(98,'furnace'),(107,'lift'),(115,'together'),(123,'practice'),(132,'last'),(144,None)]
CAP=[
 (8.2,11.5,'【德莉娅】这次，我弹给你画。'),
 (14.6,18.1,'【乔】一张学费单，就够我们两个皱眉。'),
 (20.7,24.1,'【德莉娅】我可以教琴。你的画课别停。'),
 (24.1,27.0,'【乔】我去卖画。你也别停。'),
 (28.9,33.7,'【德莉娅】找到学生了。今天的课钱。'),
 (35.6,40.2,'【乔】我也卖了一幅。买家还想再要一幅。'),
 (47.7,50.8,'两个星期后的傍晚'),
 (54.9,58.9,'【乔】你的手怎么了？'),
 (60.4,65.5,'【德莉娅】学生煮奶酪，热锅碰到我了。'),
 (67.2,71.2,'【乔】什么时候烫的？'),
 (72.5,76.9,'【德莉娅】五点。熨斗……我是说，锅。'),
 (86.2,89.3,'【德莉娅】其实，没有学生。'),
 (89.4,92.0,'【德莉娅】我在洗衣房熨衬衫。'),
 (93.4,97.8,'【乔】也没有买画的人。'),
 (101.0,106.0,'【乔】我在那家洗衣房的地下室烧锅炉。'),
 (110.6,114.7,'【乔】楼上要绷带。那个结，是我打的。'),
 (116.0,119.2,'【德莉娅】我只是不想让你放下画笔。'),
 (119.25,122.9,'【乔】我也是。不想让你放下琴。'),
 (125.3,129.6,'【德莉娅】那今天，我们一起练十分钟。'),
]
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
SERIF='/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'
@functools.lru_cache(maxsize=32)
def font(s,serif=0): return ImageFont.truetype(SERIF if serif else FONT,s,index=2)
def rr(d,b,r,c): d.rounded_rectangle(tuple(round(x) for x in b),r,fill=c)
def ell(d,b,c): d.ellipse(tuple(round(x) for x in b),fill=c)
def poly(d,p,c): d.polygon([(round(x),round(y)) for x,y in p],fill=c)
def line(d,p,c,w=2): d.line([(round(x),round(y)) for x,y in p],fill=c,width=max(1,round(w)),joint='curve')
def txt(d,xy,s,n,c,anchor=None,serif=0): d.text(tuple(round(x) for x in xy),s,fill=c,font=font(n,serif),anchor=anchor)
def mix(a,b,p):
 a=tuple(bytes.fromhex(a[1:])) if isinstance(a,str) else a
 b=tuple(bytes.fromhex(b[1:])) if isinstance(b,str) else b
 return tuple(round(x+(y-x)*p) for x,y in zip(a,b))
def smooth(p): p=max(0,min(1,p)); return p*p*(3-2*p)
def lerp(a,b,p): return a+(b-a)*p
def actor(d,x,y,s,who,face,pose='rest',p=0,prop=None,burn=False):
 f=face; bob=2.2*math.sin(p*1.6) if pose!='walk' else 5*abs(math.sin(p*8))
 if pose in ('sit','play','paint'): bob*=.45
 y+=bob
 X=lambda a:x+s*f*a
 Y=lambda b:y+s*b
 pts=lambda p:[(X(a),Y(b)) for a,b in p]
 box=lambda a,b,c,e:(min(X(a),X(c)),Y(b),max(X(a),X(c)),Y(e))
 P=lambda p,c:poly(d,pts(p),c)
 L=lambda p,c,w=2:line(d,pts(p),c,w*s)
 E=lambda a,b,c,e,color:ell(d,box(a,b,c,e),color)
 C=JADE if who=='d' else AMBER
 C2=BLUE if who=='d' else RED
 K=INK if who=='d' else '#3b2929'
 leg=10*math.sin(p*8) if pose=='walk' else 0
 seated=pose in ('sit','play','paint')
 if seated:
  L([(-12,56),(27,75),(34,107)],C2,16); L([(4,55),(40,73),(49,103)],C2,15)
  E(24,101,57,112,INK)
 else:
  L([(-13,55),(-16-leg,99)],C2,17); L([(12,55),(13+leg,100)],C2,18)
  E(-25-leg,94,-2-leg,108,INK); E(3+leg,94,32+leg,109,INK)
 if who=='d':
  P([(-29,1),(5,-13),(22,-4),(27,29),(33,66),(-31,66),(-26,28)],C)
  P([(-22,19),(18,20),(21,57),(-19,57)],JADE2)
  L([(-19,19),(-14,-1)],ECRU,3); L([(15,20),(12,-4)],ECRU,3)
 else:
  P([(-29,0),(5,-12),(23,-1),(32,65),(-31,65)],C)
  P([(-18,3),(11,-8),(21,8),(22,57),(-22,56)],C2)
  L([(-14,15),(11,14)],AMBER,2); L([(-15,26),(13,26)],AMBER,2)
 if who=='d':
  E(-28,-61,-4,-38,K); E(-39,-68,-18,-44,K)
  E(-25,-63,25,-13,K); E(-14,-57,25,-13,SKIN)
  P([(-22,-46),(-15,-63),(13,-64),(23,-54),(10,-58),(0,-49),(-8,-43),(-12,-32)],K)
  L([(-24,-57),(-30,-52),(-29,-46)],AMBER,2)
 else:
  E(-22,-63,27,-12,SKIN)
  P([(-25,-45),(-24,-58),(-13,-66),(11,-66),(26,-57),(27,-49),(20,-50),(7,-56),(-3,-50),(-11,-50),(-16,-36)],K)
 E(-15,-41,-5,-28,mix(SKIN,RED,.2))
 P([(19,-41),(30,-35),(21,-30)],SKIN)
 blink=(int(p*10)%47==46)
 L([(12,-40),(17,-40 if blink else -38)],INK,2.4)
 L([(14,-26),(21,-27)],mix(RED,K,.2),1.8)
 E(0,-33,10,-26,mix(SKIN,RED,.26))
 if pose in ('play','paint'):
  a=math.sin(p*5.1); b=math.sin(p*6.7)
  arms=[((-20,6),(3,28),(46,25+a*4)),((16,5),(31,25),(66,25+b*3))]
 elif pose=='show':
  arms=[((-20,7),(-9,31),(11,34)),((15,6),(31,20),(53,24+3*math.sin(p*3)))]
 elif pose=='iron':
  arms=[((-20,7),(-3,36),(44,42)),((15,6),(33,23),(60+13*math.sin(p*4),33))]
 elif pose=='haul':
  arms=[((-19,6),(16,29),(47,24)),((17,6),(30,20),(47,14))]
 else:
  h=7*math.sin(p*6.5) if pose=='walk' else 1.7*math.sin(p)
  arms=[((-20,8),(-25,33),(-18-h,48)),((16,8),(25,27),(21+h,46))]
 for j,arm in enumerate(arms):
  L(arm,C,12)
  dx,dy=arm[-1]
  E(dx-6,dy-6,dx+7,dy+6,SKIN)
  if burn and j==1:
   E(dx-11,dy-9,dx+10,dy+7,CREAM)
   L([(dx-10,dy-2),(dx+8,dy-3)],THREAD,2)
 if prop=='case':
  dx,dy=arms[1][-1]
  rr(d,box(dx-13,dy+3,dx+29,dy+32),3,INK)
  L([(dx-3,dy+4),(dx-2,dy-3),(dx+11,dy-3),(dx+12,dy+4)],AMBER,2)
 if prop=='portfolio':
  dx,dy=arms[1][-1]; P([(dx-9,dy),(dx+25,dy-4),(dx+28,dy+41),(dx-6,dy+42)],CREAM)
  L([(dx-3,dy+9),(dx+20,dy+6)],AMBER,2)
def window(d,x,y,w,h,day=True):
 rr(d,(x-9,y-9,x+w+9,y+h+11),3,INK)
 rr(d,(x,y,x+w,y+h),2,'#afc6b0' if day else '#426971')
 for i in range(7):
  x2=x+i*w/7; bw=w/7
  ht=h*(.22+((i*17)%9)/26)
  poly(d,[(x2,y+h),(x2,y+h-ht),(x2+bw-2,y+h-ht),(x2+bw-2,y+h)],'#77928a' if day else '#31525a')
  for j in range(2):
   rr(d,(x2+bw*.19+j*bw*.31,y+h-ht+13,x2+bw*.33+j*bw*.31,y+h-ht+24),0,ECRU if day else GOLD)
 line(d,[(x+w/2,y),(x+w/2,y+h)],INK,5)
 line(d,[(x,y+h*.53),(x+w,y+h*.53)],INK,4)
 line(d,[(x-15,y+h+3),(x+w+15,y+h+3)],ECRU,5)
def piano(d,x,y,s=1):
 rr(d,(x,y,x+194*s,y+132*s),int(6*s),INK)
 rr(d,(x+8*s,y+10*s,x+185*s,y+59*s),int(4*s),BLUE)
 line(d,[(x+12*s,y+19*s),(x+183*s,y+19*s)],JADE2,int(2*s))
 rr(d,(x-1*s,y+75*s,x+195*s,y+99*s),int(2*s),CREAM)
 for i in range(14):
  X=x+2*s+i*13.45*s; line(d,[(X,y+77*s),(X,y+96*s)],INK,1)
  if i%7 not in (0,3): rr(d,(X-3*s,y+76*s,X+4*s,y+89*s),1,INK)
 line(d,[(x+8*s,y+131*s),(x+8*s,y+150*s)],INK,5)
 line(d,[(x+182*s,y+131*s),(x+182*s,y+150*s)],INK,5)
def frame_art(d,x,y,s=1):
 poly(d,[(x-9*s,y-6*s),(x+122*s,y-13*s),(x+127*s,y+92*s),(x-7*s,y+96*s)],INK)
 poly(d,[(x,y),(x+113*s,y-7*s),(x+117*s,y+83*s),(x+1*s,y+89*s)],PAPER)
 poly(d,[(x+6*s,y+62*s),(x+33*s,y+35*s),(x+55*s,y+56*s),(x+83*s,y+24*s),(x+112*s,y+44*s),(x+114*s,y+82*s),(x+2*s,y+84*s)],JADE2)
 poly(d,[(x+1*s,y+75*s),(x+29*s,y+63*s),(x+49*s,y+71*s),(x+96*s,y+56*s),(x+114*s,y+58*s),(x+115*s,y+83*s),(x+2*s,y+89*s)],JADE)
 ell(d,(x+40*s,y+7*s,x+56*s,y+24*s),GOLD)
def stair(d,x,y,w,h):
 for i in range(7): line(d,[(x+(i-1)*w/7,y+i*h/7),(x+i*w/7,y+i*h/7),(x+i*w/7,y+(i+1)*h/7)],ECRU,2)
def weave(d,b,colour,step=10):
 x0,y0,x1,y1=b
 for x in range(int(x0),int(x1),step): line(d,[(x,y0),(x,y1)],colour,1)
 for y in range(int(y0),int(y1),step): line(d,[(x0,y),(x1,y)],colour,1)
def coin(d,x,y,s=1):
 ell(d,(x-13*s,y-10*s,x+13*s,y+13*s),'#765036')
 ell(d,(x-14*s,y-13*s,x+14*s,y+9*s),GOLD)
 d.ellipse((x-10*s,y-11*s,x+10*s,y+6*s),outline=AMBER,width=max(1,int(1.5*s)))
 line(d,[(x-4*s,y-7*s),(x-4*s,y+3*s),(x+4*s,y+3*s)],ECRU,2*s)
def hand(d,x,y,s,colour,flip=1,wrap=False):
 X=lambda v:x+flip*s*v; Y=lambda v:y+s*v
 p=lambda arr:[(X(a),Y(b)) for a,b in arr]
 poly(d,p([(-115,-32),(-12,-18),(3,-12),(9,18),(-105,30)]),colour)
 line(d,p([(-43,-25),(-45,24)]),mix(colour,INK,.4),4*s)
 poly(d,p([(-20,-14),(11,-16),(23,-14),(39,-2),(40,8),(24,16),(15,22),(-6,17),(-20,12)]),SKIN)
 if wrap:
  poly(d,p([(-25,-20),(30,-17),(41,11),(19,23),(-11,20),(-25,13)]),CREAM)
  L=lambda seq,col,w:line(d,p(seq),col,w*s)
  for i in range(4):
   L([(-17+i*10,-17),(-22+i*10,15)],ECRU,2)
  L([(-23,-4),(20,3),(39,-1)],THREAD,2)
  L([(4,0),(-2,-7),(-11,-5),(-8,3),(4,0),(12,-6),(16,3),(4,0),(8,8)],THREAD,2)
def cup(d,x,y,s,col):
 ell(d,(x+7*s,y-11*s,x+28*s,y+7*s),INK)
 ell(d,(x+10*s,y-9*s,x+25*s,y+3*s),AMBER)
 rr(d,(x-17*s,y-18*s,x+17*s,y+14*s),int(5*s),col)
 ell(d,(x-17*s,y-21*s,x+17*s,y-12*s),CREAM)
 ell(d,(x-13*s,y-19*s,x+13*s,y-14*s),'#78503b')
def iron(d,x,y,s,glow=False):
 poly(d,[(x-51*s,y),(x-35*s,y-25*s),(x-14*s,y-38*s),(x+50*s,y-36*s),(x+54*s,y+3*s)],INK)
 line(d,[(x-50*s,y),(x+54*s,y)],AMBER,4*s)
 line(d,[(x-12*s,y-38*s),(x-8*s,y-54*s),(x+36*s,y-54*s),(x+43*s,y-35*s)],INK,7*s)
 if glow: line(d,[(x-40*s,y-3*s),(x+48*s,y-3*s)],GOLD,1.4*s)
def band(d,x,y,s):
 poly(d,[(x-45*s,y-19*s),(x+40*s,y-23*s),(x+46*s,y+19*s),(x-42*s,y+24*s)],CREAM)
 for i in range(4):
  line(d,[(x+(-34+i*16)*s,y-17*s),(x+(-39+i*16)*s,y+19*s)],ECRU,1.7*s)
 line(d,[(x-45*s,y),(x+43*s,y-3*s)],THREAD,2.2*s)
 line(d,[(x,y),(x-12*s,y-8*s),(x-24*s,y-4*s),(x-13*s,y+5*s),(x,y),(x+12*s,y-10*s),(x+18*s,y-3*s),(x,y),(x+8*s,y+12*s)],THREAD,2*s)
def basket(d,x,y,s,item=False):
 poly(d,[(x-76*s,y-3*s),(x+76*s,y-3*s),(x+52*s,y+64*s),(x-51*s,y+64*s)],AMBER)
 for i in range(8): line(d,[(x+(-64+i*18)*s,y+1*s),(x+(-45+i*12.2)*s,y+62*s)],mix(AMBER,INK,.45),1.5*s)
 for i in range(4): line(d,[(x+(-74+5*i)*s,y+(10+13*i)*s),(x+(74-5*i)*s,y+(10+13*i)*s)],ECRU,2*s)
 line(d,[(x-74*s,y),(x-48*s,y-38*s),(x+48*s,y-38*s),(x+74*s,y)],INK,4*s)
 if item: band(d,x,y+5*s,s*.75)
def steam(d,x,y,p,s=.8,col=SMOKE):
 for j in range(5):
  u=(p*.49+.22*j)%1
  w=9+28*u
  dx=math.sin(p+j*2.4)*s*10
  yy=y-7-u*98*s
  cc=mix(col,PAPER,.21+.52*u)
  if .10<u<.92:
   d.arc((x+dx-w*s,yy,x+dx+w*s,yy+(16+21*u)*s),160,348,fill=cc,width=max(1,int((3-u*2)*s)))
def keyshot(d,q,t,last=False):
 d.rectangle((0,0,W,H),fill='#3c6464' if not last else '#55483f')
 poly(d,[(86,167),(887,119),(938,366),(49,414)],INK)
 poly(d,[(96,176),(875,132),(906,342),(63,395)],CREAM)
 for i in range(18):
  m=i/18
  line(d,[(lerp(96,875,m),lerp(176,132,m)),(lerp(63,906,m),lerp(395,342,m))],INK,2.5)
  if i%7 not in (0,3):
   x=lerp(96,875,m); y=lerp(176,132,m)
   poly(d,[(x-13,y),(x+12,y-2),(x+15,y+106),(x-13,y+108)],INK)
 if not last:
  for i in range(2):
   x=295+i*176+20*math.sin(t*2.9+i); y=287+i*39+5*math.sin(t*5.7+i)
   hand(d,x,y,1.20,JADE,1)
 else:
  # She plays left-handed; the wrapped right hand never takes weight.
  x=361+25*math.sin(t*1.6); y=295+5*math.sin(t*4.2)
  hand(d,x,y,1.38,JADE,1)
  hand(d,500,379,1.10,JADE,1,True)
  hand(d,708+18*math.sin(t*1.4+.5),318,1.12,AMBER,-1)
def backdrop(d,mode='room',day=True):
 if mode=='room':
  d.rectangle((0,0,W,H),fill='#547470' if day else '#3c575a')
  for i in range(31): line(d,[(i*35,0),(i*35,379)],mix(JADE,BLUE,.40 if day else .63),1)
  window(d,373,65,195,213,day)
  poly(d,[(365,282),(571,282),(736,429),(284,456)],'#7d8a70' if day else '#5a6760')
  d.rectangle((0,379,W,H),fill='#57584c' if day else '#44433d')
  for i in range(10): line(d,[(0,388+i*18),(W,388+i*18)],'#777462' if day else '#60584a',1)
  rr(d,(24,73,112,153),5,INK); rr(d,(31,79,103,145),1,ECRU)
  line(d,[(66,106),(67,89)],INK,2); line(d,[(66,106),(83,112)],INK,2)
  rr(d,(732,54,887,351),5,'#304847')
  rr(d,(746,66,875,336),3,'#76655a' if day else '#5f584d')
  line(d,[(851,230),(864,230)],GOLD,5)
  line(d,[(567,90),(670,90)],ECRU,4)
  for i in range(7): rr(d,(574+i*12,57+(i%3)*5,582+i*12,89),2,(RED,AMBER,BLUE,JADE2)[i%4])
  poly(d,[(339,444),(660,444),(704,491),(299,491)],'#705347')
  for i in range(9): line(d,[(312+i*40,484),(336+i*39,451)],'#89634e',1)
 elif mode=='street':
  d.rectangle((0,0,W,H),fill='#93a998')
  for i in range(9):
   x=i*113-35; h=191+(i*97%97 if i%2 else 32*(i%3))
   c=('#50726f','#5e7e76','#7b8e79','#43646b')[i%4]
   d.rectangle((x,278-h,x+110,395),fill=c)
   d.rectangle((x+4,270-h,x+109,280-h),fill=INK)
   for j in range(4):
    for k in range(3):
     xx=x+11+k*29; yy=296-h+j*52
     rr(d,(xx,yy,xx+15,yy+33),2,mix(c,ECRU,.59))
     line(d,[(xx+7,yy),(xx+7,yy+33)],c,1)
  d.rectangle((0,395,W,H),fill='#928679')
  for i in range(11): line(d,[(i*123-98,397),(i*169-198,538)],'#c5ad8b',2)
  line(d,[(0,436),(W,436)],'#c5ad8b',2)
 elif mode=='laundry':
  d.rectangle((0,0,W,H),fill='#b38769')
  for yy in range(0,H,45):
   line(d,[(0,yy),(W,yy)],'#946852',1)
   for x in range((yy//45%2)*28,W,57): line(d,[(x,yy),(x,yy+45)],'#946852',1)
  window(d,93,47,130,159,False); window(d,727,47,130,159,False)
  line(d,[(0,75),(W,114)],INK,2)
  for i in range(8):
   x=247+i*68; y=83+i*2
   poly(d,[(x,y),(x+51,y+3),(x+50,y+92),(x-3,y+85)],mix(PAPER,AMBER,.17+i%2*.2))
 else:
  d.rectangle((0,0,W,H),fill='#2f5053')
  for yy in range(0,H,46):
   line(d,[(0,yy),(W,yy)],'#416363',1)
   for xx in range((yy//46%2)*48,W,97): line(d,[(xx,yy),(xx,yy+46)],'#416363',1)
  for i in range(5):
   x=244+i*41; line(d,[(x,4),(x,245)],mix(JADE,INK,.35),10)
   line(d,[(x-2,4),(x-2,245)],JADE2,1)
  d.rectangle((0,397,W,H),fill='#3c4140')
  rr(d,(504,108,766,456),106,INK); rr(d,(514,116,758,443),102,'#507773')
  rr(d,(558,217,710,367),17,INK); rr(d,(575,233,691,352),14,RED)
  rr(d,(602,247,677,338),10,GOLD)
  ell(d,(612,151,661,199),ECRU); line(d,[(637,176),(645,159)],INK,2)
  line(d,[(546,416),(727,416)],AMBER,5)
@functools.lru_cache(maxsize=10)
def BACK(mode,day):
 im=Image.new('RGB',(W,H)); backdrop(ImageDraw.Draw(im),mode,day)
 return im
def table(d,y=307):
 poly(d,[(0,y+18),(960,y-33),(960,540),(0,540)],'#a37658')
 for i in range(10):
  y2=y+23+i*29
  line(d,[(0,y2),(960,y2-49)],'#875e4d',2)
def mugsteam(d,x,y,p,s=1):
 cup(d,x,y,s,JADE2); steam(d,x,y-16*s,p,s*.65)
def pan(im, z, dx, dy):
 if abs(z-1)<.0001: return im
 hw,hh=W/(2*z),H/(2*z)
 x=W/2+dx; y=H/2+dy
 return im.transform((W,H),Image.Transform.EXTENT,(x-hw,y-hh,x+hw,y+hh),Image.Resampling.BILINEAR)
def make_frame(t):
 start,shot=next((a,k) for a,k in reversed(TAB) if t>=a); q=t-start
 mode='room'
 if shot in ('depart','elapsed'): mode='street'
 if shot in ('iron',): mode='laundry'
 if shot in ('furnace','lift'): mode='furnace'
 im=BACK(mode,shot in ('room','practice') or shot=='depart').copy(); d=ImageDraw.Draw(im)
 if shot in ('piano','last'):
  keyshot(d,q,t,shot=='last')
  if shot=='piano' and q<4.9:
   poly(d,[(638,41),(899,41),(911,95),(634,94)],PAPER)
   txt(d,(772,67),'爱的牺牲',34,INK,'mm',1)
 if shot in ('room','practice'):
  piano(d,152,250,1.2)
  line(d,[(639,380),(671,199),(690,380)],INK,5)
  frame_art(d,635,219,.91)
  actor(d,201,345,.91,'d',1,'play',q,burn=shot=='practice')
  actor(d,600,341,.99,'j',1,'paint',q)
  line(d,[(556,429),(575,429)],GOLD,4)
  if shot=='practice':
   mugsteam(d,457,431,q,1.0)
   hand(d,476,422,.85,AMBER,-1); hand(d,391,427,.85,JADE,1)
 elif shot=='fee':
  table(d,164)
  poly(d,[(238,154),(519,139),(528,368),(241,387)],CREAM)
  line(d,[(255,223),(499,211)],ECRU,2); line(d,[(255,251),(499,239)],ECRU,2)
  txt(d,(380,188),'本月学费',38,INK,'mm',1)
  txt(d,(383,284),'本周到期',23,RED,'mm')
  for i in range(2):
   coin(d,632+33*i-64*smooth((q-.75-i*.5)/1.1),326+i*13,1.22)
  hand(d,712-96*smooth((q-1.0)/1.2),327,1.4,AMBER,-1)
  hand(d,299+18*smooth((q-3.0)/1.7),404,1.24,JADE,1)
 elif shot=='depart':
  rr(d,(402,225,568,398),3,INK)
  rr(d,(416,237,553,393),3,'#776652')
  poly(d,[(415,254),(488,234),(488,395),(415,393)],AMBER)
  a=smooth((q-1)/5.3)
  actor(d,449-241*a,365,.94,'d',-1,'walk',q,'case')
  actor(d,500+227*a,356,.99,'j',1,'walk',q,'portfolio')
  line(d,[(11,437),(948,437)],ECRU,2)
 elif shot in ('pay_d','pay_j','together'):
  table(d,200)
  mugsteam(d,184,265,q,1.3); mugsteam(d,782,240,q,.94)
  if shot=='pay_j' or shot=='together':
   for i in range(3): coin(d,401+i*34,286+9*(i%2),1.1)
  move=smooth((q-.55)/1.95)
  if shot=='pay_d':
   xx=254+197*move
   for i in range(3): coin(d,xx+i*34,288+9*(i%2),1.12)
   hand(d,xx-24,298,1.65,JADE,1)
   hand(d,806-112*smooth((q-3.2)/1.8),370,1.4,AMBER,-1)
  elif shot=='pay_j':
   xx=726-162*move
   for i in range(4): coin(d,xx+i*29,308+9*(i%2),1.1)
   hand(d,xx+135,317,1.65,AMBER,-1)
   hand(d,255+83*smooth((q-3)/1.8),371,1.4,JADE,1)
  else:
   hand(d,383+69*move,295,1.62,JADE,1,True)
   hand(d,693-128*move,317,1.62,AMBER,-1)
   poly(d,[(356,336),(557,328),(563,450),(350,457)],CREAM)
   txt(d,(455,355),'练习时间',25,INK,'mm')
   for i in range(6): line(d,[(377,379+i*9),(537,373+i*9)],ECRU,1)
   line(d,[(377,424),(403,390),(439,414),(471,383),(510,407)],JADE2,3)
 elif shot=='elapsed':
  rr(d,(355,211,603,366),5,'#294346')
  txt(d,(480,252),'二十四街',37,PAPER,'mm',1)
  txt(d,(480,314),'洗衣房',26,ECRU,'mm')
  for j,(x,s) in enumerate([(381,.8),(524,.84),(708,.58)]): steam(d,x,437,q+j,s, ECRU)
  for i in range(6):
   x=(i*210+q*(65+8*(i%2)))%1190-100
   actor(d,x,407+(i%3)*15,.24+(i%3)*.06,'j' if i%2 else 'd',1,'walk',q+i)
 elif shot=='wash':
  d.rectangle((0,0,W,H),fill='#3a5857')
  ell(d,(221,131,742,475),INK); ell(d,(242,147,721,447),ECRU); ell(d,(270,168,689,414),BLUE)
  for j in range(4):
   x=484+25*math.sin(q*2.8+j)
   if .15<(q+j*.3)%1<.88:
    d.arc((x-29-j*20,253-j*11,x+29+j*20,282+j*11),1,176,fill=JADE2,width=2)
  hand(d,478+25*math.sin(q*2.6),281,1.83,AMBER,-1)
  for i in range(10):
   x=482+11*(i%3)+math.sin(i+q*5)*27; y=289+((t*19+i*24)%70)
   ell(d,(x,y,x+7,y+4),mix(INK,BLUE,.25))
 elif shot=='door':
  rr(d,(685,40,902,399),7,INK); rr(d,(700,53,885,382),5,'#c6aa80')
  poly(d,[(704,57),(771,79),(771,373),(702,382)],AMBER)
  actor(d,842-121*smooth(q/3.4),354,1.29,'d',-1,'show',q,burn=True)
  actor(d,384+60*smooth((q-1)/3),358,1.25,'j',1,'rest',q)
  poly(d,[(676,382),(891,378),(687,500),(600,490)],mix(AMBER,ECRU,.2))
 elif shot=='bandage':
  table(d,114)
  line(d,[(55,97),(908,54)],INK,6)
  hand(d,489-17*smooth(q/4),266,2.6,JADE,1,True)
  hand(d,650-54*smooth((q-2)/2),283,2.0,AMBER,-1)
 elif shot=='joe':
  actor(d,455,306,3.6,'j',1,'show',q)
  band(d,680,322,1.34)
 elif shot=='slip':
  actor(d,642,307,3.45,'d',-1,'show',q,burn=True)
  if q>3.5:
   line(d,[(82,362),(300,348)],ECRU,3)
 elif shot=='iron':
  poly(d,[(0,353),(960,303),(960,540),(0,540)],'#806154')
  poly(d,[(211,316),(680,290),(785,405),(204,437)],PAPER)
  weave(d,(252,327,657,403),mix(ECRU,PAPER,.42),14)
  hand(d,466-14*smooth(q/4),362,1.65,JADE,1)
  pos=754-193*smooth((q-2.3)/2.5)
  iron(d,pos,351+(pos-560)*.055,1.62,q>2)
  hand(d,pos+41,276,1.35,'#9a5c49',-1)
  if q>4.75:
   rr(d,(527,343,560,370),9,'#bd7a59')
  for j in range(4): steam(d,pos+9*j-10,349,q+j*.6,.7)
 elif shot=='delia':
  actor(d,534,310,2.73,'d',-1,'show',q,burn=True)
  if q>2:
   for j in range(3): steam(d,274+j*12,417,q+j,.62)
 elif shot=='turn':
  table(d,193)
  hand(d,476,288,2.1,JADE,1,True)
  xx=742-132*smooth(q/4)
  poly(d,[(xx-81,194),(xx+87,182),(xx+96,293),(xx-77,304)],CREAM)
  txt(d,(xx+5,221),'二十四街洗衣房',19,INK,'mm')
  line(d,[(xx-55,245),(xx+54,239)],ECRU,1.5)
  txt(d,(xx+4,266),'地下室 · 锅炉班',18,RED,'mm')
  hand(d,xx+112,302,1.2,AMBER,-1)
 elif shot=='furnace':
  actor(d,421,353,1.7,'j',1,'haul',q)
  o=3.3*math.sin(q*2.1)
  line(d,[(462,364),(663,312+o)],INK,7)
  ell(d,(613,265+o,663,285+o),mix(RED,GOLD,.5+.45*math.sin(q*3)))
  for j in range(4): steam(d,677+j*7,315,q+j,.58,AMBER)
 elif shot=='lift':
  # Cross-section reveals the same building; actor and lift share one axis.
  d.rectangle((0,0,W,271),fill='#a5745e')
  window(d,694,37,115,130,False); window(d,113,36,115,130,False)
  line(d,[(0,264),(W,264)],PAPER,8); line(d,[(0,276),(W,276)],INK,8)
  actor(d,619,174,.83,'d',-1,'show',q,burn=True)
  actor(d,340,417,.79,'j',1,'haul',q)
  line(d,[(476,31),(476,496)],ECRU,2)
  Y=417-262*smooth((q-1.0)/4.5)
  basket(d,476,Y,.88,True)
  line(d,[(476,7),(476,Y-33)],GOLD,3)
  txt(d,(49,206),'楼上',20,CREAM)
  txt(d,(49,420),'地下室',20,CREAM)
 z=1.0
 if shot in ('joe','slip','delia','bandage','iron','turn'): z=1.025+q*.005
 elif shot in ('room','practice','elapsed','furnace','door'): z=1.020+q*.0035
 if z>1: im=pan(im,z,(z-1)*35,(z-1)*11); d=ImageDraw.Draw(im)
 # Mild print grain, fixed in screen coordinates, does not flicker.
 im=ImageChops.add(im,GRAINA,scale=1,offset=-4)
 d=ImageDraw.Draw(im)
 caption=next((line for a,b,line in CAP if a<=t<b),'')
 if caption:
  bb=d.textbbox((W/2,487),caption,font=font(27),anchor='mm')
  rr(d,(bb[0]-17,449,bb[2]+17,508),9,INK)
  txt(d,(W/2,479),caption,27,CREAM,'mm')
 if t>143.07: im=Image.blend(im,BLACK,smooth((t-143.07)/.93))
 return im
rng=np.random.default_rng(12)
a=rng.integers(0,8,(H,W),dtype=np.uint8)
GRAINA=Image.fromarray(a).convert('RGB')
BLACK=Image.new('RGB',(W,H),INK)
if __name__=='__main__':
 if '--check' in sys.argv:
  stamps=[start+(TAB[i+1][0]-start)*.56 for i,(start,k) in enumerate(TAB[:-1])]
  sheet=Image.new('RGB',(960,math.ceil(len(stamps)/4)*155),PAPER)
  draw=ImageDraw.Draw(sheet)
  for i,t in enumerate(stamps):
   x=i%4*240;y=i//4*155
   sheet.paste(make_frame(t).resize((240,135),Image.Resampling.LANCZOS),(x,y))
   txt(draw,(x+6,y+135),f'{t:.1f}s {TAB[i][1]}',15,INK)
  sheet.save('vis-grid.jpg',quality=88)
 elif '--frame' in sys.argv:
  t=float(sys.argv[-1]); make_frame(t).save(f'frame-{t:.1f}.jpg',quality=92)
 else:
  cmd=['ffmpeg','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','20','-maxrate','775k','-bufsize','1550k','-pix_fmt','yuv420p','-map_metadata','-1','-movflags','+faststart','-y','picture.mp4']
  ff=subprocess.Popen(cmd,stdin=subprocess.PIPE)
  for f in range(T*FPS):
   ff.stdin.write(make_frame(f/FPS).tobytes())
   if f%240==0: print(f'frame {f}/{T*FPS}',flush=True)
  ff.stdin.close()
  if ff.wait(): sys.exit(1)
