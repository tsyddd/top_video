# 2026-12-14 云端运行记录：《请签收最后一颗流星》

输入是当周公开资料人工核对后导入（NASA 事实、B 站与 YouTube 视频候选），不是全站爬取结果。风格来源用公开说明和 Astra 的创作取舍，未读取或下载参考视频。创作阶段由 GPT‑6.3 Astra 实例完成，本示例通过 `astra-handoff` 复现，未请求在线模型 API。模型 API 模式和模型回执记录见项目 README。

音乐来自作者发布的 CC BY 4.0 录音，授权、热度证据和编辑信息见 CREDITS.md。工程包不附原曲；重跑可从 [作者页](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1400011) 自行下载合法录音。制作裁剪和原创音效可由生产模块复现。

以下从仓库根目录执行，`$RUN` 和 `$CLIP` 代表你自己的输出目录和临时工程目录（命令示例使用 Bash）：

```bash
npm ci --prefix production
npx --prefix production hyperframes browser ensure
RUN=out/2026-geminids
CLIP="$RUN/meteor-film"
CREATIVE=examples/current-run
mkdir -p "$CLIP"
cp "$CREATIVE/meteor-film/index.html" "$CLIP/index.html"
cp production/node_modules/gsap/dist/gsap.min.js "$CLIP/gsap.min.js"
python production/mix_bgm.py --audio /path/to/licensed-Monkeys-Spinning-Monkeys.mp3 \
  --spec "$CREATIVE/music-cues.json" --output "$CLIP/score.wav"
python workflow.py run --workdir "$RUN" --as-of 2026-12-14T12:09:00Z \
  --inputs "$CREATIVE/weekly-sources.json" --references "$CREATIVE/references.json" \
  --provider astra-handoff --handoff "$CREATIVE/astra-creative.json" \
  --duration 84 --db library/cloud-weekly.sqlite --render --project "$CLIP" --draft-only
```

这是完整故事片制作工程，不是默认动态分镜模板。原片的 3D 路线另行验证，**这个剧情版不是 Blender 成片**。不发布到任何平台。

更新版 workflow 会留下带 unreviewed 标记的复现片；如需放行，按 QUALITY.md 另对最后的 MP4 审片。
