import math,subprocess,random,sys
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,DUR=960,540,24,144
r=random.Random(1914)
N='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
S='/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
def font(size,serif=False): return ImageFont.truetype(S if serif else N,size,index=2)
F=font(26); Fsmall=font(16); Title=font(78,True); Place=font(18)
clip=lambda x:min(1,max(0,x))
mix=lambda a,b,p:a+(b-a)*p
def ease(x):
    x=clip(x); return x*x*(3-2*x)
def gradient(top,bot):
    im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im)
    for y in range(H): d.line((0,y,W,y),fill=tuple(int(mix(a,b,y/H)) for a,b in zip(top,bot)))
    return im
def line(d,pts,fill,w): d.line(pts,fill=fill,width=max(1,int(w)),joint='curve')
def base():
    im=gradient((22,31,47),(95,111,112));d=ImageDraw.Draw(im)
    for n in range(20):
        y=50+n*5; x=r.randint(-120,780)
        line(d,[(x,y),(x+r.randint(45,220),y)],(48+n,57+n,67+n),r.choice([1,2]))
    d.ellipse((130,40,168,78),fill='#d3d0b1')
    d.ellipse((138,32,172,66),fill='#202c3f')
    # London roofs and chimney stacks
    for n,x in enumerate(range(-22,W,31)):
        hh=r.randint(22,87); bw=r.randint(26,48); y=209-hh
        c=r.choice(['#2e3c49','#3a4350','#2f3e4b','#44505a'])
        d.polygon([(x,y+12),(x+bw*.55,y-8),(x+bw,y+11),(x+bw,210),(x,210)],fill=c)
        d.rectangle((x+8,y-15,x+12,y+5),fill=c)
        for wx in range(x+6,x+bw-4,9):
            for wy in range(y+20,195,11):
                d.rectangle((wx,wy,wx+2,wy+4),fill=r.choice(['#9c825e','#d0a77b','#58646a','#56616a']))
    d.rectangle((0,210,W,274),fill='#52656b')
    for y in [219,226,246,252,266]: line(d,[(0,y),(W,y)],'#65767a',1)
    for i in range(44):
        x=i*23; d.rectangle((x,174,x+2,284),fill='#1c3038')
        d.polygon([(x-2,174),(x+1,169),(x+4,174)],fill='#1c3038')
    line(d,[(0,198),(W,198)],'#1b3038',4);line(d,[(0,263),(W,263)],'#293d45',4)
    # arcing path, gravel and foreground
    d.polygon([(0,270),(960,259),(960,490),(0,540)],fill='#45535c')
    d.polygon([(0,399),(260,360),(960,324),(960,492),(0,540)],fill='#505b62')
    for _ in range(1050):
        x=r.randrange(W); y=r.randrange(275,H); ln=r.randrange(2,16)
        line(d,[(x,y),(x+ln,y)],r.choice(['#46555c','#54636a','#4e5c63','#627076']),1)
    for x,yy,sz in [(82,44,1.15),(876,70,.85)]:
        d.polygon([(x-14,456),(x+17,455),(x+5,250),(x+16,yy),(x-5,yy),(x-13,239)],fill='#23333f')
        for bx,by in [(-120,144),(-72,173),(-56,113),(103,97),(78,136),(47,80)]:
            line(d,[(x,yy+140),(x+bx*.47,by+60),(x+bx,by)],'#23333f',max(3,8*sz))
            for _ in range(4):
                xx=x+bx+r.randrange(-21,21); vy=by+r.randrange(-18,19)
                line(d,[(x+bx*.54,by+55),(xx,vy)],'#273944',2)
    # warm halo rendered once; cannot hide the clue through a lighting cut
    halo=Image.new('RGBA',(W,H)); hl=ImageDraw.Draw(halo)
    for i in range(102,0,-2):
        a=int(44*(1-i/102)**1.8); hl.ellipse((706-i,154-i,706+i,154+i),fill=(243,176,86,a))
    im=Image.alpha_composite(im.convert('RGBA'),halo).convert('RGB');d=ImageDraw.Draw(im)
    d.polygon([(694,344),(721,344),(710,328),(710,175),(702,175),(702,328)],fill='#202a33')
    d.polygon([(691,146),(697,174),(717,174),(722,146),(707,134)],fill='#192835')
    d.polygon([(695,148),(701,168),(714,168),(718,148),(707,137)],fill='#e7b16c')
    d.polygon([(702,148),(704,167),(711,167),(714,148),(707,141)],fill='#f9d291')
    line(d,[(707,137),(707,169)],'#7d583e',2)
    d.ellipse((210,399,665,438),fill='#35454f')
    for x in [279,594]:
        line(d,[(x,346),(x-8,404),(x+10,426)],'#1b232c',8)
    for y in [315,328,341]:
        d.rounded_rectangle((245,y,627,y+10),3,fill='#59483f',outline='#241f26',width=2)
        line(d,[(253,y+3),(620,y+3)],'#a17857',2)
    d.polygon([(245,352),(624,352),(649,368),(231,368)],fill='#8b604b',outline='#2a2429',width=2)
    d.polygon([(231,368),(649,368),(643,377),(236,377)],fill='#43383a')
    return im
BG=base()
def hcol(hexes): return tuple(hexes)
HERO=('#485466','#363f50','#d5a283','#b67e65','#252f3c','#a06f56')
YOUNG=('#986d56','#6c4d46','#e0ac8b','#a87156','#423840','#dda875')
OLD=('#536760','#34463f','#c49980','#906a5f','#253841','#d09865')
def person(d,x,y,s,who,pose='sit',face=1,t=0,act=0,look=0):
    a,b,skin,shade,cap,trim=who
    sitting=pose in ('sit','pat','read','reachseat')
    walk=pose=='walk'
    bend=pose in ('bend','search')
    u=math.sin(t*math.tau*1.64); step=u if walk else 0.
    bob=1.8*abs(u) if walk else .5*math.sin(t*3)
    sgn=face
    def p(dx,dy): return (x+dx*s*sgn,y+(dy-bob)*s)
    def poly(points,co): d.polygon([p(*q) for q in points],fill=co)
    def stroke(points,co,w): line(d,[p(*q) for q in points],co,w*s)
    def oval(xx,yy,ww,hh,c):
        aa=p(xx,yy);bb=p(xx+ww,yy+hh)
        d.ellipse((min(aa[0],bb[0]),min(aa[1],bb[1]),max(aa[0],bb[0]),max(aa[1],bb[1])),fill=c)
    oval(-27,49,58,10,'#2c3944')
    if sitting:
        for z in [-1,1]:
            stroke([(-z*5,1),(13+z*5,12),(17+z*6,49)],b,12)
            stroke([(16+z*6,49),(27+z*7,52)],cap,8)
            stroke([(19+z*6,53),(29+z*7,53)],'#8d7471',1)
    else:
        for z in [-1,1]:
            knee=(z*4+step*z*14,25)
            foot=(z*9+step*z*22,51-8*max(0,step*z))
            stroke([(z*8,0),knee,foot],b,12)
            stroke([foot,(foot[0]+11,foot[1]+1)],cap,8)
            stroke([(foot[0]+2,foot[1]+4),(foot[0]+12,foot[1]+4)],'#938176',1)
    hshift=(22 if bend else (act*8 if pose=='read' else 0))
    tilt=21 if bend else 0
    poly([(-18,3),(-18,-21),(-13+hshift,-54+tilt),(11+hshift,-53+tilt),(19+hshift*.48,-31+tilt),(19,7),(0,11)],a)
    poly([(2+hshift*.65,-51+tilt),(18+hshift*.5,-42+tilt),(19,7),(8,10),(4,-18)],b)
    stroke([(hshift+3,-48+tilt),(hshift*.4+4,-15),(7,7)],trim,1.4)
    for bt in (-35,-25,-15): oval(5+hshift*.4,bt,2,2,'#bba78b')
    poly([(-8+hshift,-56+tilt),(-5+hshift,-69+tilt),(6+hshift,-67+tilt),(12+hshift,-51+tilt)],shade)
    fwd=2*look
    oval(-17+hshift+fwd,-94+tilt,34,42,skin)
    poly([(11+hshift+fwd,-80+tilt),(20+hshift+fwd,-73+tilt),(14+hshift+fwd,-68+tilt),(10+hshift+fwd,-66+tilt)],skin)
    poly([(-16+hshift,-82+tilt),(-12+hshift,-66+tilt),(-8+hshift,-61+tilt),(-10+hshift,-82+tilt)],shade)
    if who==OLD:
        poly([(5+hshift,-66+tilt),(15+hshift,-66+tilt),(10+hshift,-55+tilt),(-3+hshift,-56+tilt)],'#d7c6ad')
    blink=(t+.73*(who==YOUNG))%4.2<.09
    oval(7+hshift+fwd,-80+tilt,4,1.3 if blink else 3,'#342b32')
    stroke([(7+hshift+fwd,-85+tilt),(12+hshift+fwd,-85+tilt)],shade,1.2)
    stroke([(10+hshift+fwd,-63+tilt),(14+hshift+fwd,-63+tilt)],'#774c47',1)
    # brim and crown separate silhouettes
    if who==YOUNG:
        poly([(-21+hshift,-87+tilt),(-11+hshift,-98+tilt),(5+hshift,-102+tilt),(17+hshift,-94+tilt),(18+hshift,-86+tilt),(25+hshift,-84+tilt),(8+hshift,-82+tilt)],cap)
    else:
        poly([(-23+hshift,-86+tilt),(-14+hshift,-90+tilt),(-9+hshift,-107+tilt),(12+hshift,-105+tilt),(16+hshift,-90+tilt),(26+hshift,-88+tilt),(20+hshift,-84+tilt)],cap)
        stroke([(-12+hshift,-92+tilt),(15+hshift,-91+tilt)],trim,3)
    shoulder=(-8+hshift*.8,-45+tilt)
    if pose=='pat':
        hand=(mix(5,20,act),-6+6*act); el=(-12,-11)
    elif pose in ('offer','reachseat'):
        hand=(24+25*act,-25); el=(12,-22)
    elif pose=='read':
        hand=(28+5*act,-20); el=(4,-19)
    elif bend:
        hand=(34+12*act,32+9*act); el=(17,12)
    elif walk:
        hand=(11-step*18,-4); el=(4-step*10,-19)
    else:
        hand=(19,-6); el=(0,-15)
    stroke([shoulder,el,hand],b,11)
    oval(hand[0]-4,hand[1]-4,9,8,skin)
    if who==OLD and not sitting:
        cx=20 if not bend else 39
        stroke([(cx,-7),(cx+2,20),(cx+3,50)],'#332728',2.6)
        stroke([(cx-6,-7),(cx,-7),(cx+2,-5)],'#bf8e62',2.7)
    if pose=='read':
        poly([(16,-37),(39,-39),(41,-19),(20,-17)],'#b6aa93')
        for j in range(5):stroke([(21,-34+j*2.6),(36,-35+j*2.5)],'#70675e',.65)
    return p
def soap(d,x,y,s=1,rot=0,mark=True):
    # x/y refer to wrapper centre
    def p(dx,dy):
        return (x+s*(dx*math.cos(rot)-dy*math.sin(rot)),y+s*(dx*math.sin(rot)+dy*math.cos(rot)))
    d.polygon([p(-22,-10),p(19,-10),p(26,-3),p(20,9),p(-19,11),p(-25,3)],fill='#c8aa80',outline='#735b45',width=max(1,int(s)))
    line(d,[p(-17,-10),p(-9,1),p(-18,10)],'#99734d',s)
    line(d,[p(21,-9),p(15,0),p(21,8)],'#987753',s)
    line(d,[p(-9,0),p(15,0)],'#936f51',s*.75)
    if mark and s>.24:
        q=p(1,-2); k=5.2*s
        d.ellipse((q[0]-k,q[1]-k,q[0]+k,q[1]+k),fill='#784c3c')
        d.ellipse((q[0]-k*.24,q[1]-k*1.05,q[0]+k*1.13,q[1]+k*.47),fill='#c8aa80')
def glove(d,x,y,s=1):
    d.rounded_rectangle((x-12*s,y-5*s,x+11*s,y+4*s),radius=max(1,int(3*s)),fill='#3e4047',outline='#a09077',width=max(1,int(.65*s)))
    d.polygon([(x+1*s,y-4*s),(x+8*s,y-8*s),(x+10*s,y-7*s),(x+6*s,y-3*s)],fill='#3e4047')
    line(d,[(x-8*s,y-4*s),(x-8*s,y+4*s)],'#806f64',max(1,int(s)))
def coin(d,x,y,s=1):
    d.ellipse((x-7*s,y-7*s,x+7*s,y+7*s),fill='#d3a15e',outline='#f3c985',width=max(1,int(s)))
    d.ellipse((x-4*s,y-4*s,x+4*s,y+4*s),outline='#927250',width=max(1,int(s/2)))
def hand(d,x,y,s,who,side=1):
    def q(a,b):return (x+a*s*side,y+b*s)
    d.polygon([q(-105,-25),q(-34,-34),q(-30,20),q(-105,40)],fill=who[0],outline=who[1],width=2)
    d.polygon([q(-42,-32),q(-26,-28),q(-23,20),q(-39,21)],fill=who[5])
    d.polygon([q(-30,-22),q(-2,-24),q(12,-20),q(25,-11),q(20,-4),q(8,-8),q(35,-1),q(29,7),q(10,6),q(24,11),q(17,17),q(4,11),q(-6,15),q(-27,13)],fill=who[2],outline=who[3],width=1)
    line(d,[q(-8,-9),q(6,-5),q(13,-3)],who[3],1.4*s)
def insertion(tag,u,t):
    im=gradient((30,42,53),(75,83,83));d=ImageDraw.Draw(im)
    for i in range(26):
        y=190+i*12
        line(d,[(50,y),(910,y-22)],'#647177',1)
    if tag in ('drop','clue','flash','cane','gloveshot'):
        # detailed geometry repeats the bench angle and confirms the object path
        d.polygon([(126,171),(727,121),(829,226),(215,291)],fill='#8d6650',outline='#bd9064',width=4)
        d.polygon([(216,291),(829,224),(814,246),(226,317)],fill='#4e3b3b')
        for i in range(5):
            y=184+i*20; line(d,[(149+i*16,y),(753+i*16,y-58)],'#ac815c',2)
        d.polygon([(365,297),(402,293),(396,436),(381,460),(360,455),(368,423)],fill='#273940')
        d.polygon([(676,264),(693,264),(705,406),(689,421),(674,417),(678,394)],fill='#273740')
        if tag=='drop':
            x=mix(723,867,ease(u));d.polygon([(x-111,106),(x+69,44),(x+77,289),(x+6,335),(x-86,305)],fill=OLD[0],outline=OLD[1],width=3)
            line(d,[(x-65,276),(x-32,270)],OLD[5],3)
        elif tag=='flash':
            x=mix(723,867,ease(u));d.polygon([(x-111,106),(x+69,44),(x+77,289),(x+6,335),(x-86,305)],fill=OLD[0],outline=OLD[1],width=3)
            line(d,[(x-65,276),(x-32,270)],OLD[5],3)
            p=clip((u-.32)/.38); soap(d,mix(x-58,640,p),mix(279,420,p*p),1.02,mix(-.25,.31,p),True)
        elif tag=='cane':
            h=3*abs(math.sin(u*17));line(d,[(602,71),(646,422-h)],'#332628',12)
            line(d,[(600,71),(643,415-h)],'#b98b60',3)
            d.ellipse((629,418-h,658,435-h),fill='#47464c')
        elif tag=='gloveshot':
            p=ease(u); glove(d,405,mix(288,429,p),1.75)
        else:
            glove(d,405,429,1.68)
            p=ease((u-.22)/.63)
            if p>.04: hand(d,mix(678,563,p),mix(441,208,p),1.75,HERO,-1)
            soap(d,mix(640,505,p),mix(420,177,p),mix(1.05,3.0,p),mix(.31,-.15,p),True)
    elif tag=='trade':
        d.polygon([(51,121),(912,121),(912,172),(51,172)],fill='#3a4754')
        for xx in range(60,910,34):d.rectangle((xx,124,xx+3,159),fill='#665a64')
        pp=ease((u-.26)/.38)
        hand(d,mix(335,476,ease(u*2)),275,2.3,HERO,1)
        hand(d,mix(663,519,ease(u*2.1)),295,2.3,YOUNG,-1)
        xx=mix(457,552,pp);yy=mix(261,278,pp)
        soap(d,xx+28,yy-25,1.33,-.12,True);coin(d,xx-10,yy,1.4)
        d.polygon([(xx-39,yy+12),(xx-5,yy+8),(xx+2,yy+28),(xx-31,yy+35)],fill='#d9cdb2')
        for k in range(3):line(d,[(xx-34,yy+17+k*4),(xx-7,yy+13+k*4)],'#78675b',1)
    elif tag=='pocket':
        ux=ease(u*2); 
        d.polygon([(245,45),(666,37),(696,518),(228,512)],fill=YOUNG[0],outline=YOUNG[1],width=5)
        line(d,[(443,51),(458,468)],YOUNG[1],8)
        for i in range(5):d.ellipse((456,99+i*46,475,116+i*46),fill='#aa8e74')
        d.polygon([(291,288),(376,277),(364,319),(309,329)],fill='#4f4043')
        d.polygon([(524,280),(603,290),(592,330),(535,316)],fill='#4f4043')
        for sx,sg in [(337,1),(552,-1)]:
            hx=sx+sg*mix(-55,30,ux)
            hand(d,hx,326-mix(0,40,ux),1.53,YOUNG,sg)
            d.polygon([(hx-18,301),(hx+19,292),(hx+14,344),(hx-16,350)],fill='#d5c2a4',outline='#988668')
    return im
def flash_claim(u,k):
    im=gradient((75,58,56),(144,105,74));d=ImageDraw.Draw(im)
    cr='#e0bd87'; muted='#ab8c6f'
    d.rounded_rectangle((80,65,880,457),radius=22,outline='#e6c595',width=2)
    d.text((117,90),'他讲的经过',font=Fsmall,fill=cr)
    d.text((758,90),'主观想象',font=Fsmall,fill=cr)
    slide=21*ease(u)-10
    if k==0:
        line(d,[(168,380),(789,380)],cr,3)
        for x in [230,566]:
            d.rectangle((x+slide,208,x+slide+140,380),outline=cr,width=3)
            d.polygon([(x+slide-12,208),(x+slide+70,151),(x+slide+152,208)],outline=cr,width=3)
            d.rectangle((x+slide+45,298,x+slide+90,380),outline=muted,width=3)
            for j in range(3):d.rectangle((x+slide+23+j*34,238,x+slide+43+j*34,260),outline=muted,width=2)
        line(d,[(205+slide,365),(394+slide,175)],'#e6a67d',4)
        line(d,[(430,270),(517,270),(501,258)],cr,3)
        line(d,[(516,270),(501,283)],cr,3)
        d.text((263+slide,188),'旧旅店',font=Fsmall,fill=cr)
        d.text((590+slide,188),'新旅店',font=Fsmall,fill=cr)
    else:
        for idx,x in enumerate([224,487,714]):
            d.ellipse((x-63+slide,205,x+63+slide,331),outline=muted,width=2)
            if idx==0:
                d.rectangle((x-36+slide,249,x+36+slide,289),outline=cr,width=2)
                line(d,[(x-36+slide,250),(x+slide,273),(x+36+slide,250)],cr,2)
            elif idx==1:
                soap(d,x+slide,268,1.5,-.1,False)
            else:d.text((x-10+slide,251),'？',font=F,fill=cr)
        line(d,[(310,270),(398,270)],cr,2);line(d,[(579,270),(628,270)],cr,2)
    return im
def camera(im,cx,cy,z):
    ww=W/z;hh=H/z
    x=max(0,min(W-ww,cx-ww/2));y=max(0,min(H-hh,cy-hh/2))
    if z<=1.001:return im
    return im.transform((W,H),Image.Transform.EXTENT,(x,y,x+ww,y+hh),resample=Image.Resampling.BILINEAR)
def stage(t,tag,u):
    im=BG.copy();d=ImageDraw.Draw(im)
    if tag in ['open','rise','youngin','talk','reply','leave','stand','chase','catch','exit','return','oldin','kneel','answer','after']:
        # Background silhouettes are never used as plot evidence.
        bx=(208+(t*17)%660)
        d.ellipse((bx-4,203,bx+3,212),fill='#394c56')
        line(d,[(bx,212),(bx-1,230),(bx+3,238)],'#394c56',4)
    if tag=='open':
        person(d,337,362,1,HERO,'read',1,t)
        person(d,540,360,1,OLD,'sit',-1,t)
        return camera(im,475,295,1.02+u*.11)
    if tag=='rise':
        p=ease(u)
        person(d,338,362,1,HERO,'read',1,t)
        person(d,540+94*p,360+6*p,1,OLD,'sit' if u<.12 else 'walk',1,t)
        return camera(im,545,306,1.1+u*.12)
    # the soap on the floor is natural-scale, in the bench shadow until 63 s.
    if t<71.3:
        soap(d,618,416,.24,.17,False)
    if tag=='youngin':
        p=ease(u);person(d,339,362,1,HERO,'read',1,t)
        person(d,mix(841,542,p),mix(372,360,p),1,YOUNG,'walk' if u<.86 else 'sit',-1,t)
        return camera(im,550,316,1.03+u*.14)
    if tag in ('talk','reply'):
        person(d,339,363,1.01,HERO,'sit',1,t, look=.3 if tag=='reply' else 0)
        motion=.32+.55*abs(math.sin(u*3))
        person(d,543,360,1,YOUNG,'reachseat' if tag=='talk' else 'sit',-1,t,motion)
        return camera(im,495 if tag=='talk' else 381,306,1.22+u*.13)
    if tag=='refuse':
        person(d,339,363,1,HERO,'sit',1,t,look=1.1-.7*u)
        return camera(im,361,279,2.26+.22*ease(u))
    if tag=='leave':
        p=ease(u);person(d,340,362,1,HERO,'sit',1,t)
        person(d,543+284*p,361+11*p,1,YOUNG,'walk',1,t)
        return camera(im,520,318,1.13)
    if tag=='stand':
        p=ease(u)
        person(d,345+45*p,362+3*p,1,HERO,'sit' if u<.24 else 'bend',1,t,p)
        if u>.21:glove(d,410,416,.45)
        return camera(im,396,323,1.29+u*.07)
    if tag=='chase':
        p=ease(u)
        person(d,380+315*p,365+4*p,1,HERO,'walk',1,t)
        person(d,780+63*p,367,1,YOUNG,'walk' if u<.74 else 'stand',1,t)
        return camera(im,593+85*p,310,1.06+u*.12)
    if tag=='catch':
        p=ease(u);person(d,667+13*p,364,1,HERO,'offer',1,t,p);person(d,811-16*p,363,1,YOUNG,'offer',-1,t,p*.75)
        return camera(im,737,312,1.57+u*.12)
    if tag=='exit':
        p=ease(u);person(d,685,364,1,HERO,'offer',1,t,1-p)
        person(d,795+278*p,364-23*p,1-.38*p,YOUNG,'walk',1,t)
        return camera(im,738,307,1.1-u*.062)
    if tag=='return':
        p=ease(u);person(d,691-254*p,367,1,HERO,'walk',-1,t)
        return camera(im,464,322,1.16-u*.15)
    if tag=='oldin':
        p=ease(u);person(d,431,360,1,HERO,'sit',1,t)
        person(d,871-313*p,371,1,OLD,'walk' if u<.83 else 'search',-1,t)
        return camera(im,583,302,1.06+u*.13)
    if tag=='kneel':
        person(d,408,365,1,HERO,'offer',1,t,.58*ease(u))
        person(d,598,365,1,OLD,'search',-1,t,.68+u*.31)
        return camera(im,514,330,1.32+u*.22)
    if tag=='elder_detail':
        person(d,579,362,1,OLD,'offer',-1,t,.45+.4*ease(u))
        return camera(im,557,278,2.18+.19*ease(u))
    if tag=='realize':
        person(d,413,361,1,HERO,'sit',1,t,look=-.8+1.75*ease(u))
        return camera(im,420,275,2.5+.23*ease(u))
    if tag=='answer':
        person(d,413,361,1,HERO,'sit',1,t,look=-.6)
        person(d,579,362,1,OLD,'offer',-1,t,ease(u))
        return camera(im,528,314,1.54+u*.15)
    if tag=='after':
        p=ease(u);person(d,404,364,1,HERO,'sit',1,t,look=.8)
        person(d,584+53*p,365,1,OLD,'search' if u<.44 else 'walk',1,t)
        return camera(im,488,309,1.24-u*.237)
    return im

shots=[
 (0,5.5,'open'),(5.5,11,'rise'),(11,16,'drop'),(16,22,'youngin'),(22,30,'talk'),
 (30,36,'claim0'),(36,43,'claim1'),(43,47,'talk'),(47,52,'reply'),(52,57,'pocket'),
 (57,60.6,'leave'),(60.6,63,'refuse'),(63,68,'stand'),(68,71.3,'gloveshot'),(71.3,80,'clue'),(80,86,'chase'),
 (86,93,'catch'),(93,101,'trade'),(101,107,'exit'),(107,112,'return'),(112,117,'oldin'),
 (117,123.8,'kneel'),(123.8,124.9,'cane'),(124.9,126.0,'answer'),(126.0,129.8,'elder_detail'),(129.8,131,'realize'),(131,136,'flash'),(136,144,'after')
]
subtitles=[
 (19.9,25.8,'打扰了。能借我一点钱过夜吗？'),
 (25.9,29.8,'我今天刚到伦敦。'),
 (30.3,35.9,'原来的旅店拆了，车夫送我去另一家。'),
 (36,41.8,'我寄了信，出门买肥皂。'),
 (42,46.8,'现在连旅店在哪条街都想不起来。'),
 (47.2,51.6,'那块肥皂呢？'),
 (53.4,56.8,'大概掉了。'),
 (86.7,92.5,'等一下。是我看错了。'),
 (93.1,98.0,'椅子底下。这是你丢的吧？'),
 (98.1,102.4,'拿着。这是我的地址。'),
 (102.5,106.6,'多谢。'),
 (117.8,122.9,'您在找什么？'),
 (125,130.9,'一块肥皂。我在纸上画了个月牙。')
]
@lru_cache
def label(s,title=False):
    canvas=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(canvas)
    if title:
        d.text((143,147),'黄 昏',font=Title,fill='#f2ddae',stroke_width=1,stroke_fill='#3c3c4a')
        d.text((148,239),'伦敦 · 三月',font=Place,fill='#d9c8a9')
        line(d,[(148,274),(260,274)],'#c29466',1)
    else:
        b=d.textbbox((0,0),s,font=F)
        width=b[2]-b[0]
        d.rounded_rectangle(((W-width)/2-18,464,(W+width)/2+18,511),radius=8,fill=(16,22,32,216))
        d.text((W/2,490),s,font=F,anchor='mm',fill='#fcf3d8')
    return canvas
def frame(t):
    a,b,k=next((x for x in shots if x[0]<=t<x[1]),shots[-1]);u=clip((t-a)/(b-a))
    if k.startswith('claim'): im=flash_claim(u,int(k[-1]))
    elif k in ('drop','clue','flash','cane','gloveshot','trade','pocket'):im=insertion(k,u,t)
    else:im=stage(t,k,u)
    if .3<t<5.45:
        q=label('',True);alpha=ease((t-.3)/.7)*ease((5.45-t)/.8)
        if alpha<.999:
            m=q.getchannel('A').point(lambda p:int(p*alpha));im.paste(q,(0,0),m)
        else:im.paste(q,(0,0),q)
    if t>=141.85:
        im=Image.blend(im,Image.new('RGB',im.size,'#141d29'),ease((t-141.85)/2.15))
    for s,e,sub in subtitles:
        if s<=t<e:
            q=label(sub);im.paste(q,(0,0),q);break
    return im
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='check':
        for t in [2,8,14,20,27,33,39,50,55,60,66,74,81,88,96,104,111,115,121,124,128,134,140]:frame(t).save(f'frame-{t:03}.png')
    else:
        cmd=['ffmpeg','-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','20','-maxrate','780k','-bufsize','1400k','-pix_fmt','yuv420p','-map_metadata','-1','-movflags','+faststart','picture.mp4']
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for n in range(DUR*FPS):p.stdin.write(frame(n/FPS).tobytes())
        p.stdin.close()
        if p.wait():raise SystemExit('encode failed')
