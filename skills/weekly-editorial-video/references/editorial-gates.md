# 新版叙事和声音关卡

## 1. 先锁「因为，所以」，不要先配歌

- 无配乐播放粗剪。第一次看的人应指出：人物原先要什么、被什么阻挡、如何选择、哪个结果迫使下一拍发生。删掉一拍问后续还成立吗；可删且无影响的节拍要压缩或重写。低对白片用动作、视线与物品状态交代。
- 角色与观众的知情不同步可以是悬念；每个角色依据的事实须来自此前画面或对白。知识标识写角色名，如 `少女:门锁已松`。把「观众相信 X → 看见 Y → 改信 Z」和早先可见的线索分别标出。
- 连续时间、因果引用、已知事实、回收顺序由代码校验。代码不判断一句文字是不是真的因果，也不判断伏笔是否拍清；Astra 应另做删拍、盲看、和源片逐段核对。

`story.json` 顶层为 `duration_seconds, initial_knowledge, beats, payoffs, turn`：
- 每拍 `id,start,end,goal,action,outcome,cause,knowledge_in,learns`，首拍 `cause:[]`；之后因果引用只允许已发生的节拍 ID。推荐 `because` 写通过反事实检验的理由；可用 `knowledge_evidence` 把新事实 ID 对应到本节拍具体画面或对白。
- `payoffs` 含 `setup,payoff,clue,reinterpretation`；`turn` 含 `beat,choice,consequence`。结尾应由选择导致，而不只是彩蛋突然出现。

## 2. 先决定声音做什么，再选材料

记录每拍音乐要表现人物、观众还是现场；写哪一秒、因何动作进入和退出；何处保对白或关键声。音乐与画面可同向，也可用反向对比改变理解，但不能提前揭示转折。比较旋律或乐句，保留同一旋律动机在情绪变化后的再现。峰值、BPM 或热门标签不等同于音感。

`music-plan.json` 顶层：`duration_seconds,windows,cues`。窗口 `beat,start,end,kind,reason`；`music` 和 `quiet` 必须完整划分每拍。按片中声音职责分小段，不以画面换场决定必须换歌。有意留白记为何以及何时再进。曲条为 `file,offset,start,end,role,gain_db`，路径相对计划文件。角色听得到的音乐为 `diegetic`，画外配乐为 `score`，拟音为 `foley`；只有前两者计入覆盖。曲源许可仍走原关卡，许可和署名单独给文字。

在同一粗剪出 A/B/无配乐试听，锁视频、对白、拟音；音乐响度大致相当，试听跨过决定/揭示的段落。写 A 与 B 如何影响观众理解、是否盖住主声、哪句旋律可辨；没实际播放不填「已听」。先验证粗剪，再核查准确的候选。

## 3. 正式审片前测覆盖、听准确候选

```sh
python workflow.py sound-finalize --session out/case-sound --output out/candidate.mp4 --music-stem out/editorial-session/music-stem.wav
python workflow.py editorial-preflight --story out/editorial-session/story.json --music-plan out/editorial-session/music-plan.json --music-stem out/editorial-session/music-stem.wav --report out/editorial-session/editorial-report.json
python workflow.py review --video out/candidate.mp4 --editorial-session out/editorial-session --allow-upload --output out/approved.mp4
```

音乐独立轨从候选的同一 FFmpeg 混音分支导出，不包含底片对白或拟音。预演用相同音轨计划先跑，不必先渲染完整高清画面；最终混音变更后重新预检，再听最终候选。新版无法用 `--legacy-sound-only` 绕过。预检标出曲源耗尽、漏配乐、越入留白的时间点，重叠覆盖只计一次。静音扫描阈值为 −55 dB，最小检测静音 0.35 秒，极轻旋律、乐句可辨性和观众反应不能靠它判断。只有计划没有独立轨时为 `pending_stem`；实测通过只是 `measured`，并未听验或批准投稿。

正式审片前，由实际播放的人在审查目录写 `listening.json`：
```json
{
  "method": "human_listening",
  "video_sha256": "<准确候选 MP4 的 SHA-256>",
  "preflight_sha256": "<editorial-report.json 的 SHA-256>",
  "entire_final_listened": true,
  "same_picture_ab_control_listened": true,
  "notes": [
    {"time": 5.0, "observation": "记实际听到的进入点与主声"},
    {"time": 10.0, "observation": "记实际听到的转折、留白、回归或遮挡"}
  ]
}
```

该文件是实际听验记录，不是程序替人认证听过。新版会重跑预检，检查候选、实际混音的同源独立轨、曲源及时间窗与报表一致，然后才进入独立 Astra 审片；只有用户明确允许才送审。未走完的成片是待审样片，不是平台可自动发布的稿件。旧存档只在显式兼容模式按原规则复审，不能把新版写成旧版。

证据基础：Trabasso 等的[因果连接与事件重要性](https://www.sciencedirect.com/science/article/pii/0749596X85900488)、Hoeckner 等[配乐影响人物理解](https://apexlab.uchicago.edu/docs/papers/FilmMusic.pdf)、剪辑师 Jim Harrison 的[场景标记与配乐剪辑访谈](https://designingsound.org/2018/08/30/creating-fluidity-with-music-editing-an-interview-with-jim-harrison/)。文献用于设计检查，不声称某个阈值来自论文。
