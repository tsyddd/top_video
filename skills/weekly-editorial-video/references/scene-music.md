# 配乐关卡：先标场景，后挑现成曲

1. 从 `build` / `run` / `demo` 导出的 `sound-scenes.template.json` 复制出 `marks.json`。逐场填写 `emotion_change`（例如「好奇 → 认出被骗」）、`priority_sound`（例如「空车把敲地，前后不压声」）；`intent` 选 `none`（进退均 null）或 `audition`（`cue_in`、`cue_out` 是本场内、全片起算的秒数）。动作和场次勿改。尚不写曲名。没有实际配音就只写字幕及环境声。
2. 以仓库为工作目录。每次修订换新的 session 名字，旧稿留存。

```sh
python workflow.py sound-lock --plan out/weekly/production-plan.json --marks out/weekly/marks.json --session out/mix-v1
```

3. 这时才填 `out/mix-v1/tracks.json`：每个 audition 段两首不同现成录音，文件用绝对路径或相对 session 的路径，offset 为源曲切入秒。用创作者原发布页和许可条款，不用搜索摘要或平台热门标签冒充授权。填写作者、曲名、出处、许可链接、改动、对应动作、授权证据；确认已发行、覆盖 B 站及 YouTube、允许同步及编辑、可仅在发布简介等片外文字署名。要求片内署名、平台不符、权利不清、NC/ND 均换曲。本地核验字段、链接格式和文件，不联网确认许可真假。若有额外法定声明，另随文字说明附上。
4. 用可信、无署名、无 BGM 的本地 MP4，包含对白或现场声轨；先用与正片等长的粗剪做比较。每段导出同一约 20 秒（不足则全长）的 A/B/无音乐，保留底声，候选音乐同一响度目标和淡入淡出，峰值保护不自动增益。不要混入外部配音或者旧配乐；工具不会替人分离音乐。

```sh
python workflow.py sound-audition --session out/mix-v1 --dry out/weekly/dry.mp4
```

5. 在 `audition/decision.json` 对每场选择 `A` / `B` / `none`，写原因。听清动作、旋律和进退，别让配乐先于剧情剧透。必要时选择不铺乐。只在真实听验和核查画面无声明后，才将两个确认字段置 true；试听未通过不交付。全片无 BGM 也听查底片。候选不同于最终画面时，换 session 对定稿复验。输入变动会阻断默认路径。FFmpeg 使用局部文件混音，不识别画内文字；正式审核另查片尾、画面、声音和字幕。

```sh
python workflow.py sound-finalize --session out/mix-v1 --output out/candidate.mp4
# 仅在用户明确许可上传最终视频，且有 API 额度时才执行下一步
python workflow.py review --video out/candidate.mp4 --allow-upload --output out/approved.mp4
```

6. MP4 只带视频和音轨，不保留源文件标签、章节、外挂轨；对白字幕需在视频画面中。技术编码标签允许保留。片外给 `*.credits.txt`（仅入选曲及改动；如发布，按授权完整放入简介，私发文字不能替代公开署名）。音效、底片及其他作品的说明需另行补齐。保留 `*.sound.json` 在工作目录供升版核验，不是影片附件。本地哈希用于检出意外改动，不能证明权属或实际听感。

**需要用户试听时**：填入暂选 A/B/none 和理由，确认字段留 false。用 `python workflow.py sound-preview --session out/mix-v1 --output out/audition.draft.mp4` 导出完整待试听稿和独立曲目文字，不生成正式放行凭据。不能把它说成已听验或有自动化审片结果。确认后再跑 sound-finalize，并用带时间点的反馈修订。

新版流程见 [叙事与配乐质量手册](editorial-gates.md)：每拍时间需由音乐需求或有意留白完整标注。活跃配乐中断、源提前结束、声效单独存在，都不能靠一句「本片有 BGM」通过。full mix 及同源 music stem 要核对；真正听验失败留在待审。
