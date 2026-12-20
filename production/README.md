# 制作模块：动态分镜与正式工程

这里使用 **HyperFrames 官方 CLI 0.10.43** 渲染 HTML/SVG，GSAP 3.15.1 控制时间轴。Python 只校验计划、组装工程、合成示意音轨和验收输出，不绘制视频帧。没有模型调用、自动发布或下载原片。

## 运行

在仓库根目录执行。推荐 Python 3.10+、Node.js 24、npm、FFmpeg（含 ffprobe）、Chrome/Chromium 和中文字体（Noto Sans CJK SC 或微软雅黑）。首次安装 npm 依赖和准备浏览器可能需要联网。CLI 从本模块的 node_modules/.bin 或 PATH 查找，也可传入 --hyperframes 指定可信的可执行文件路径。

```sh
npm ci --prefix production
python production/render.py --plan production/sample.json --output out/sample.mp4
# 也可用项目主入口：
python workflow.py render --plan production/sample.json --output out/sample.mp4
```

若找不到浏览器，按 [HyperFrames 官方文档](https://github.com/heygen-com/hyperframes) 先准备浏览器，或设置环境变量 HYPERFRAMES_BROWSER_PATH 指向本机可执行文件。若 CLI 运行在另一台计算机，应确保该机器上也有中文字体、可读的资源和足够的临时空间。已有全局 CLI 但缺少 GSAP 时仍应运行上面的 npm ci。

## 输入与限制

[示例计划](sample.json) 是一个 JSON 对象。title、logline 是非空字符串；duration_seconds 是总秒数；scenes 按顺序列出 1 至 300 个镜头，每个镜头必须有 duration_seconds，以及非空的 caption、visual、audio 文本。时长须为 0.5 至 1800 秒之间的数字，分镜总和和总时长误差不超过 1 毫秒。分镜模式每页字幕至少需 1 秒，推荐每镜 3 至 6 秒、每页不超过 35 个汉字；建议片名简短。文本按数据处理，不会执行计划中包含的脚本。

默认产物是 **960×540、12 fps 的 2D 动态分镜**，用于对照字幕、情绪、节奏、镜头时长，不是通用文生视频模型。可在 [animatic.html](animatic.html) 修改画面及动效，在 [render.py](render.py) 修改关键词及音轨策略。
制作计划可带 `preview_preset`（quiet_suspense、bright_adventure、minimal_editorial），用来调整示意预演的配色、运动速度和音乐脉冲。

- visual 以关键词匹配清晨/日出、雨景、列车/车窗，未匹配时使用夜间城市。重叠关键词优先顺序为清晨、雨、列车。标题与镜号常驻；caption 自动换行分页，并均分该镜头时长。
- audio 使用原创合成钢琴式音色，雨声、节拍或敲击关键词触发额外质感；静音、无声、无音乐等词使整镜静音。不是自然语言音效合成，不会生成对白或人声。相同计划使用同一随机种子、时间轴和音符；跨机器字体、浏览器及编码器可能不同，不保证字节级相同。
- 不建议把未经审阅的输入直接当作正式成片。上游计划缺少具体资产时，请改用正式工程并进行人工审片。

## 正式制作

准备一个**可信的本地 HyperFrames 工程**，含 index.html、所需字体、素材、可定位的时间轴和完整音轨。将其设计为与计划总秒数一致。工程中的 JavaScript 会由浏览器执行，只使用自己编写或审核过的工程。该模式不更改工程内容、不追加模板字幕或音乐，输出分辨率、帧率及是否有音轨由工程自身决定。HyperFrames 可能会在工程中生成缓存或运行记录。

```sh
python production/render.py --plan out/production-plan.json --output out/final.mp4 --project ./my-hyperframes-project
# 也可以通过主入口:
python workflow.py render --plan out/production-plan.json --output out/final.mp4 --project ./my-hyperframes-project --draft-only
```

## 验收与排错

```sh
python production/render.py --plan production/sample.json --output out/sample.mp4 --validate-only
python -m unittest discover -s production -p 'test_*.py'
```

--validate-only 只做结构、时长与路径校验，不做工具和浏览器实测。直接执行 production/render.py 时可用 --workers 1 至 8 修改并发（默认 2）。所有渲染路径先写临时文件，用 ffprobe 检查流与时长，再用 FFmpeg 全帧解码；校验通过才替换目标 MP4。正式工程允许无音轨，默认分镜模式要求有音轨。成功时标准输出为 JSON，日志在标准错误；失败退出码非零，不覆盖旧成片。工具校验不能保证画面构图、素材授权或内容准确，发布前仍需人工审核。

实测：Linux x86-64、Node 24、HyperFrames 0.10.43、GSAP 3.15.1、Chromium 158。16 秒样例完整渲染；另经主入口实测了独立的 2 秒无声工程。未在 Windows 或 macOS 实机验证。

主工作流的正式模式会将导出留作待审候选，Astra 放行后才复制为正式文件。只有技术预演或需要先做后期才用 --draft-only；低层 render.py 不提供内容放行。见 [QUALITY.md](../QUALITY.md)。
