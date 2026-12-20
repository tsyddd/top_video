# 从底本到剧本，再到可拍的场景

选择原作的**具体版本**，不要只凭标题生成。入库的是出处、改编权依据、自写梗概和卡片，不是作品全文或自动下载器。先在库中确认有权用于改编，再排戏；片内不放作者、许可和来源，单独保存并在需要时写入发布说明。角色和动作应来自原作允许的范围或明确标作改编。真实人物仍用原有事实核查分支。

- **只读技法**：BBC Writers、Script Slug 等抽取冲突如何建立、场景何处升级、为何在某帧切开；不获取剧本全文用于翻拍。参考卡标 `reference-only`，不能用于 `adapt`。使用影片、录音、现代译本或插画须分别核权。
- **候选底本**：查[维基文库](https://zh.wikisource.org/)、[Project Gutenberg](https://www.gutenberg.org/)、[Pratham / StoryWeaver](https://prathambooks.org/cc/) 或 [pb-source](https://github.com/global-asp/pb-source)。古文直接读原作，按发行地核对；开放授权作者、版本、译者、改动和署名要求逐篇核实。库名从不代表一刀切授权。片内署名强制、使用范围不明则不选。
- **创作和复审**：第一遍列每个角色的目标、阻碍、哪一场由谁改变局势，再把最关键的视觉线索放入早期镜头，给收束预留时间。第二遍检查每场目标、动作、**导致的变化**和线索回收。两场只有地名和台词不同却没有新后果，就合并；靠旁白解释的反转，改为可见动作。第三遍逐场反问：删掉后面还成立吗？谁付出代价？观众能看懂吗？片长不够就压缩，不拿三分钟硬填。校验器只能查结构和完全重复的动作结果，因果、审美、授权都要编辑复核。参考 [Terra Screenwriter](https://github.com/rockmoons/terra/blob/main/skills/screenwriter/SKILL.md) 的角色/节拍预算与改稿思路和 [OpenMontage](https://github.com/OpenMontageInc/OpenMontage/blob/main/skills/pipelines/animation/script-director.md) 的场面调度；未复制执行外部技能。所有 AI 工作固定 GPT‑6.3 Astra。
- **离线示例**：在项目根目录执行。仅记录示例剧本与来源，不访问网络；改编后的红绳为分镜新增线索。

```sh
python workflow.py story-intake --source examples/story/pear-source.json --plan examples/story/pear-plan.json --workdir out/pear --db out/ideas.sqlite
python workflow.py library source --db out/ideas.sqlite
python workflow.py library script --db out/ideas.sqlite
```

需要现场创作时，先用不带 `--plan` 的 `story-intake` 录入已核实的自写 summary 卡，再运行以下可选命令。仅显式调用才使用已配置的 OpenAI API，可能计费；不使用其他模型。此分支从用户确认的卡片直达场景，不自动选题或发布。

```sh
python workflow.py adapt --source-id SOURCE_ID --db out/ideas.sqlite --duration 180 --workdir out/new-cut
```

查看 `story-review.json` 和 `story.credits.txt`，再根据 `sound-scenes.template.json` 进入[选曲步骤](scene-music.md)。音乐、音效、故事的署名说明以片外文字合并交付。使用 `--db` 指定共享库；若省略，故事库默认位于工作目录的 `story-library.sqlite`。
