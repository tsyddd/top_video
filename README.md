# 热点 → 剧本库 × 风格库 → 视频

这是独立的本地工程，不依赖 Streamflow，也不自动发布。编剧、分镜、音画节奏借用 [OpenMontage cinematic](https://github.com/OpenMontageInc/OpenMontage/blob/main/pipeline_defs/cinematic.yaml) 的公开流程，视频渲染使用 [HyperFrames](https://github.com/heygen-com/hyperframes) 官方 CLI。这里的 Python 是把阶段和数据连起来的胶水，不是新的视频引擎，也不是完整部署 OpenMontage。

## 流程

```text
过去 168 小时的证据
├─ 热点（授权 JSON / HTTPS RSS） → 选题 Agent → 选题库 → 剧本 Agent → 完整剧本库
└─ 视频候选（YouTube 官方 API / B 站授权 JSON）
   → 有权使用的观察笔记或视频 → 风格 Agent → 风格库
完整剧本 + 风格库 → 匹配 Agent → 选中风格 + 修改意见
→ 制作计划 → HyperFrames 视听预演 / 你另行制作的 HyperFrames 工程 → MP4
```

默认每轮产多个原创选题，按第一条写一份完整剧本；通过 ID 复用任意入库选题再写。风格是可以跨周累积、迭代和重选的，公开视频仍是参考而非制作素材。选题和视频候选按日期过滤，不保证是全站排名或七日新增播放。没有为 B 站配置授权爬取接口，只提供人工整理或授权出库数据的导入。平台数据不自动下载视频/字幕，不用于自制跨站热度分。

## 1. 不用密钥，先跑示例（Windows PowerShell 或 macOS/Linux）

需要 Python 3.10+。先解压，再运行：

```text
python workflow.py demo
python workflow.py library idea --db out/demo-library.sqlite
python workflow.py library script --db out/demo-library.sqlite
python workflow.py library style --db out/demo-library.sqlite
```

这会保存 3 个固定示例选题、1 份 18 秒完整剧本、2 张风格卡、匹配结果和制作计划。示例参考来自此前自制的两支片，只用带时间点的观察笔记；**demo 没有调用 Astra，也不是实时平台采样**。demo 使用固定截止点验证七日窗口，不受你何时运行影响。

如要重渲染，安装 Node.js 22.19+、FFmpeg/ffprobe 和 HyperFrames 所需浏览器（详见 [渲染文档](https://github.com/heygen-com/hyperframes/blob/main/docs/guides/rendering.mdx)）：

```text
npm ci --prefix production
npx --prefix production hyperframes browser ensure
python workflow.py demo --render --draft-only
```

输出：`out/collected.json`、`out/editorial.json`、`out/script.json`、`out/production-plan.json`、`out/demo-library.sqlite` 和 `out/video.mp4`。也可传 `--workdir out/某期` 分开保存各期。

## 2. 运行真实任务

运行依赖：Python 3.11+、FFmpeg/ffprobe；本地证据图片用 `python -m pip install -r requirements.txt`。正式 HyperFrames 另需 Node/npm，3D 另需 Blender。环境变量在自己机器上设置，不要写入源码或通过聊天转发：

- `YOUTUBE_API_KEY`：仅在给出 `--youtube-query` 时使用。
- `OPENAI_API_KEY`：`--provider astra` 创作或明确授权 `review --allow-upload` 时使用，会产生 API 用量。没有密钥或权限则待审，不降级。
- 配置来源和数据格式见 [INGEST.md](INGEST.md)。可选 `--rss HTTPS_URL`，只填你有权自动访问的公开源。

```text
python workflow.py collect --workdir out/weekly --inputs my-sources.json --youtube-query "AI short film" --youtube-query "AI animation story"
python workflow.py build --workdir out/weekly --provider astra --duration 150 --references my-references.json
```

生产渲染前须执行 [v4 完整流水线](docs/PIPELINE-V4.md) 的选题、脚本、分镜预审和场景配乐登记，并传入 `--run-dir`。仅加 `--render` 不会跳过这些阶段。正式制作前先看 `editorial.json` 里的故事、声音线索及风格理由。要改选，可调用 `python workflow.py library idea` 和 `python workflow.py library style` 查看 ID，再给 `build` 传 `--idea-id` 或 `--style-id`；曾保存的剧本/风格不会被覆写。

### 参考片输入

从 `collected.json` 取候选的 `id`，看片后只记录可迁移做法，不导入原文台词、音乐或镜头：

```json
{
  "references": [{
    "reference_id": "替换为候选 id",
    "source_url": "https://example.com/video",
    "observations": [
      {"time": "0:19", "detail": "切到手部特写，同时配乐收低，留下环境声。"}
    ]
  }]
}
```

另有两个路径：
- 自己的旧片可加 `"external_authorized_reference": true`，不要求它是近七日候选。
- 真让 Astra 看视频：文件已由你通过 OpenAI Files API 以 `purpose=user_data` 上传后，在参考记录添加 `openai_file_id` 与 `"authorized_for_processing":true`，运行时显式给 `--allow-video-read`。程序不会自行下载平台原片，也不会替你上传。没有文件时，用你提供的带时间戳观察。参考片只有 URL 不算看过片。见 [video_read](https://developers.openai.com/api/docs/guides/tools-video-understanding)。

## 3. 预演不等于正片

默认渲染器是固定场景模板做的 2D **动态分镜**（字幕、节奏、合成音频），不是把任意视觉描述变成新角色、写实动画或专业配乐。Astra 的 `production-plan.json` 是具体画面和声音的制作单；默认模板不能保证还原其自由文字指令或风格。要做《一段安静》这类定制成片，用该制作单在 Codex 中按 [HyperFrames 官方 Skill](https://github.com/heygen-com/hyperframes/tree/main/skills/hyperframes) 编写可编辑项目（或把你授权的 3D/视频镜头导入），再运行：
三种内置预演风格会实际调整配色、运动和合成音频节拍；自由描述仍需正式工程实现。

```text
python workflow.py render --workdir out/weekly --run-dir out/weekly --project path/to/my-hyperframes-project --draft-only
```

只用来源可信的工程目录，因为其中的网页脚本在浏览器里运行。默认检查输出时长和完整解码，不替代审片：检查字幕、素材权限、开场、声音线索及是否无意复刻原片。项目从不替你投稿。

## 测试与范围

```text
python -m unittest discover -s tests -v
python -m unittest discover -s production -p 'test_*.py' -v
```

测试包括固定输入、窗口、外部 API 测试替身、数据库、剧本/风格阶段和渲染计划。真实账号、API 额度、授权 B 站全站数据和自动投稿不在测试范围内。运行环境不要自动使用普通账号 Cookie 或访问非授权接口。输出与本地 SQLite 不提交；密钥保存在自己的环境变量里。

## 云端模式与 3D 支路

创作模型固定 `gpt-6.3-astra`，脚本不提供换模型的开关，也不降级。CLI 可以直接调用该模型（`--provider astra`，需要自己的 API Key），也可以导入 **已在 GPT-6.3 Astra 实例中完成**的结构化交接结果（`--provider astra-handoff --handoff path/to/result.json`）。导入只检查声明和结构、保存、渲染，不会重复调用模型；不是远端自动创作服务，也不可把任意 JSON 改标签后宣称是 Astra 输出。数据取回、配乐混音、HyperFrames、Blender、FFmpeg 都是工具，不会调用第二个 AI 模型。

```text
python workflow.py blender --demo --draft-only --output out/3d-preview.mp4
python workflow.py blender --run-dir out/weekly --script /path/to/trusted-scene.py --audio /path/to/licensed-audio.wav --output out/3d.mp4 --draft-only
```

Blender 只执行可信本地 Python 场景或 `.blend` 工程；Astra 按分镜编写或操作工程后，Blender 用 3D 模型、灯光和相机渲染，并不是直接把任意剧本当作 3D 文件。详见 [生产说明](production/BLENDER.md)。可独立导出 3D，或把 3D 镜头交给 HyperFrames 做标题、剪辑与音轨合成。

热门配乐分开检查「热度证据」和「可用于本成片的许可」。`production/mix_bgm.py` 可按秒混入有许可的本地音乐，并要求保存曲名、作者、来源、许可和编辑说明。没有可用许可时，不抓取平台原声，不自动换成冷门音乐冒充热门。API 模式会核对返回模型并在运行报告中保存阶段名、请求模型、返回模型及响应 ID。许可声明、署名和改动只能单独交付文字，不能进视频或文件标签。

## 从底本库编剧

`story-intake` 将可改编底本与只读技法参考分库存类，支持自写改编计划和 `adapt` 生成的场景。参见[库、示例和剧本 Skill](skills/weekly-editorial-video/references/screenwriting.md)。底本改编支路不改变原有热点筛选与纪实核验约束。可先离线运行 `python workflow.py story-intake --source examples/story/pear-source.json --plan examples/story/pear-plan.json --workdir out/pear`。

## 先标场景，再挑曲

默认 `demo` 和没有自有项目的动态分镜仍为技术预演，合成节拍不是正片音乐。正式制作请使用[配乐关卡手册](skills/weekly-editorial-video/references/scene-music.md)：`sound-lock → sound-audition → sound-finalize → editorial-preflight → review`。先做同长分镜粗剪试听；最终镜头变化后再对准确成片复核。新版见[叙事与配乐质量手册](skills/weekly-editorial-video/references/editorial-gates.md)，源长、音乐独立轨和场景窗均参与实测；有意留白单独记。明确无配乐也可以通过，不能省略审片。人工确认原发布页及许可，不联网推定授权。

## 成片审片门槛

所有正式影片都要从 [v4 完整流水线](docs/PIPELINE-V4.md) 开立 run，经过因果、分镜预审、实测配乐和逐镜头监督。首轮输出永远是候选，移位、穿模或不能确认都退回。只有人耳听验、真实原生 GPT-6.3 Astra 音画审片和当前文件版本全部通过，才允许 `review --output` 和 `pipeline-delivery`；无密钥/无授权时明确停在待审。详见 [QUALITY.md](QUALITY.md)。

## 创作方向：先有共鸣，再有风格

正式 Astra 创作默认 `humanistic`（人文议题：一个真实处境和一个能看懂的视觉线索）。讲人物默认采用真人关键选择，显式选 `verified-person` 并提交依据；虚构只在明确选 `fiction` 时做。历史人物的证据不受近 7 日热点窗口限制。旧 demo、旧的 Astra 交接包保持原样，不能证明新规则已实际执行。

```bash
python workflow.py build --workdir out/weekly --provider astra --duration 150 \
  --story-mode verified-person --story-sources my-facts.json --references my-references.json
```

`my-facts.json` 是 `{"sources":[{"id":"bio-01","person":"人物姓名","title":"原始材料名称","url":"https://example.org/source","verified_facts":["已经从该来源核实的事件或原话"]}]}`；示例链接和事实是占位，不可作为来源。人物模式拒绝无来源输入或仅引用热点的选题。程序检查格式、引用和来源是否随选题传下去；编辑仍需核对事实与实际原文一致。复用已有真人选题时，事实笔记从原选题读取。不自动获取或转用参考片 BGM。

工作分工看仓库内的 [weekly-editorial-video skill](skills/weekly-editorial-video/SKILL.md)。把 `skills/weekly-editorial-video/` 放入你的 Codex skills 目录可供调用；它不是全局或账号设置。在流程里先做短有声样段再渲染；音乐随情绪段落变化，短震只用于一个关键动作，字幕保持稳定。严禁把静帧观察标成完整音轨分析、把本地抽查标成远端审核通过。

### B站离线投稿包（恢复）
`python workflow.py bili-package --run-dir out/weekly --video final.mp4 --cover-4x3 cover43.jpg --cover-16x9 cover169.jpg --brief brief.json --output upload.zip`。
brief 含 title、description、section、tags、ai_generated:true、local_qa，必要时 additional_credits 文本列表。须有匹配的配乐放行凭据与片外署名；两个封面必须真实 JPEG 对应比例。检查分区、话题、AI 声明和版权后，创作者自行提交。不会登录、上传、发布或修改源影片；正式文件须与 v4 已放行 run 完全匹配；离线打包不是平台审核或发布。

## 模式 B · 原创动漫剧本与参考帧

独立入口 anime.py 使用第三方网关 https://api3.mcben.top/v1/responses 和 gpt-6.3-astra。剧本使用结构化输出，参考帧使用 image_generation 工具。网关会收到创作要求和各场视觉描述，调用可能收费。原 workflow.py 的服务配置保持不变。

安装 requirements.txt 后，在 PowerShell 运行以下命令。密钥仅在当前进程使用。

```powershell
$env:MCBEN_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'API Key' -AsSecureString)).Password
python anime.py --brief "雨夜车站，成年女画师把旧车票折成纸船，三场共15秒" --out out/rain --frames 1
Remove-Item Env:MCBEN_API_KEY
```

默认生成 script.json 和第一场的 frame-001.png。--frames 0 仅写剧本，--frames 3 生成前三场各一张。相同 brief 和目录会复用已有剧本与图片，修改剧本后请移走需要重做的帧。场间共享文字描述，暂未传入角色参考图。输出供分镜预演使用，正式成片仍需经过 V4 制作审核。
