import json
def w(name,v):
    open(name,'w').write(json.dumps(v,ensure_ascii=False,indent=2)+'\n')

dur=144
beats=[
 ('bench',0,16,'戈茨比在昏暗公园等天色再暗一点。','老人起身离开；大衣擦过椅角，手杖两声。戈茨比埋在报纸里。','在同一张长椅留下有来历、但归属未明的东西。',[],['傍晚同坐长椅'],['老人从长椅离开']),
 ('plea',16,47,'年轻人求借一点钱过夜；戈茨比想判断值不值得帮。','年轻人坐在老人刚离开的位置，请求过夜钱，称旅店搬了，出来买肥皂忘了新旅店名。插画标明是他的说法。','关于肥皂的说法成为一个可查证的细节。',['bench'],['老人从长椅离开'],['年轻人自称买过皂']),
 ('reject',47,63,'戈茨比要求证据。','年轻人翻两只空口袋后离开。戈茨比未借钱。','依据缺少证据做出第一次判断。',['plea'],['年轻人自称买过皂'],['青年拿不出皂']),
 ('find',63,83,'戈茨比准备离开，弯腰捡掉下的手套。','灯光里，他看见靠长椅角的肥皂，纸上有月牙印；拿起追上年轻人。','将存在的物证误当作归属的证据。',['bench','plea','reject'],['年轻人自称买过皂','青年拿不出皂'],['椅脚有月牙皂']),
 ('lend',83,107,'戈茨比想弥补一次错判。','追上年轻人，交出肥皂、硬币和地址。年轻人拿皂往街口走。','另一次判断已经变成不可立即挽回的行动。',['find'],['椅脚有月牙皂','年轻人自称买过皂'],['青年拿走钱与皂']),
 ('elder',107,128,'老人折返找自己的物品；戈茨比想帮。','椅角下，老人描述丢了一块肥皂，自己在纸上画了月牙。手杖再次敲两声。','物证本身没错，错的是把它默认属于年轻人。',['bench','find','lend'],['老人从长椅离开','椅脚有月牙皂','青年拿走钱与皂'],['月牙皂属于老人']),
 ('payoff',128,144,'戈茨比想知道自己漏看了哪一步。','回到开头镜头，相同衣角另一侧露出真实掉落的肥皂；回现实，青年已不在街口。','不追回钱，以眼神和空椅收束：物证和故事吻合，不等于来历吻合。',['bench','elder'],['月牙皂属于老人','青年拿走钱与皂'],['老人的纸包从衣角掉落'])
]
bec={
 'bench':'两个人共享一张椅子，随后两位陌生人坐了同一位置，给误认同一物件留下可能。',
 'plea':'老人离开腾出座位，年轻人坐下后把借钱的理由变为可以要求举证的陈述。',
 'reject':'年轻人把钱用在肥皂上的说法等同提出了一件实物，戈茨比才问他拿出来。',
 'find':'刚听过肥皂的细节，在同一椅角看到它，戈茨比把时间和地点的吻合误当作归属。',
 'lend':'相信纸包证明青年无辜，戈茨比追上去纠正自己的拒绝。',
 'elder':'皂已经被青年拿走，真正失主只能空手返回，在原位置搜索并指出纸上的记号。',
 'payoff':'老人知道包装记号，和第一个衣角镜头合起来才足以推翻戈茨比的推断。'
}
visible={
 'bench':'00:05.5–00:16 老人站起，衣角掠过先前的座位。',
 'plea':'00:36–00:43 有主观想象标记的肥皂意象及年轻人的对白。',
 'reject':'00:52–00:57 两只翻出来的旧衬里空着。',
 'find':'01:11.3–01:20 俯拍包装、半月记号与手套处于一张长椅下。',
 'lend':'01:33–01:41 两只手之间同时出现并交接皂、硬币、地址。',
 'elder':'02:04.9–02:10.9 老人描述不是随便一块肥皂，而是包装上的月牙。',
 'payoff':'02:11–02:16 相同衣角反视点能看到皂掉落。'
}
w('story.json',dict(title='黄昏',source='https://www.gutenberg.org/files/269/269-h/269-h.htm#DUSK',
    duration_seconds=dur,initial_knowledge=['傍晚同坐长椅'],
    beats=[dict(id=a,start=b,end=c,goal=d,action=e,outcome=f,cause=g,knowledge_in=h,learns=i,because=bec[a],knowledge_evidence={k:visible[a] for k in i}) for a,b,c,d,e,f,g,h,i in beats],
    payoffs=[dict(setup='bench',payoff='payoff',clue='老人的手杖两声、大衣挂在椅角。',reinterpretation='衣角擦响被忽略，第二视点才看见物证从那个人身上掉落。'),dict(setup='find',payoff='elder',clue='皂的包装有半月标记。',reinterpretation='青年讲的是物品种类，老人能辨认包装记号。')],
    turn=dict(beat='lend',choice='他听信物证就属于青年，追上去，并交出钱与皂。',consequence='真主人回来后，他才知道答应借钱的推断少了一步。')))
cues=[
 dict(file='gymno3.ogg',offset=2.8,start=0,end=72.4,role='score',gain_db=-3.5,fade_in=.8,fade_out=1.1,job='陌生人归属未明，先在可疑与同情之间保持距离。'),
 dict(file='gymno1.ogg',offset=7.6,start=71.3,end=123.8,role='score',gain_db=-3.5,fade_in=1.1,fade_out=2,job='从发现肥皂到借钱；较宽的旋律代表戈茨比确信自己先前判断错了，不替青年背书。'),
 dict(file='gymno3.ogg',offset=4.6,start=124.9,end=144,role='score',gain_db=-4.5,fade_in=.28,fade_out=2.2,job='老人说出月牙，先前主题回返；让开头的线索再被理解一次。'),
]
windows=[]
for a,b,c,*_ in beats:
    if a=='elder':
        windows += [dict(beat=a,start=b,end=123.8,kind='music',reason='温和陈述仍延续误信'),dict(beat=a,start=123.8,end=124.9,kind='quiet',reason='把一拍留给拐杖与衣料，避免音乐预告肥皂归属'),dict(beat=a,start=124.9,end=c,kind='music',reason='老人说出月牙，开场主题回到前景')]
    else: windows += [dict(beat=a,start=b,end=c,kind='music',reason=dict(bench='远景主题保留寻常的黄昏气息',plea='让青年解释而不提前判定真假',reject='不切歌，保持疑问延续',find='包装出现后才改变乐句',lend='用宽阔旋律表现借钱时主角的把握',payoff='开头旋律回返支撑第二视点与结尾')[a])]
w('music-plan.json',dict(duration_seconds=dur,windows=windows,cues=cues))
