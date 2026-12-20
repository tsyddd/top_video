# 《种梨》实例：完整编剧和声音工作流

- 两条采样输入：B站第三方日档与 YouTube 公开单条索引。前者保存的是日档日期，不声称是视频上传日；都不是全平台榜单。
- 使用在本次创作中明确指定的 GPT-6.3 Astra 实例编剧，再通过 `astra-handoff` 录入阶段结果；这不是在线 API 回执。两版渲染与局部画面复查由 Astra 参与。
- `examples/pear-run/` 含底本卡、风格来源、逐场剧本和配乐标记，原著/许可均为外部文字，未嵌入视频；不附原曲、音效录音或成片。
- 主故事七场，180 秒。觉察转折只在植种至结果段试听（74–110 秒），车把揭晓保留现场声。不固定音乐流派。
- 模拟 API 测试与手写 Astra 交接均不能替代真正的远程视频审查。发布前仍要使用实际听审、持有逐曲授权确认并走审片流程；没有授权不会上传发布。

在仓库根目录，通过交接复现编剧、底本核对与声音时间表：

```sh
E=examples/pear-run
O=out/pear-repro
python workflow.py run --workdir "$O" --as-of 2026-12-15T16:57:00Z   --inputs "$E/weekly-sources.json" --references "$E/references.json"   --provider astra-handoff --handoff "$E/astra-creative.json" --duration 180   --db "$O/video-library.sqlite"
python workflow.py story-intake --workdir "$O" --source "$E/source.json"   --plan "$E/production-plan.json"
python workflow.py sound-lock --session "$O/sound-session"   --plan "$E/production-plan.json" --marks "$E/sound-scenes.json"
```

接下来按项目声音参考文档检索、试听和独立交付说明。
