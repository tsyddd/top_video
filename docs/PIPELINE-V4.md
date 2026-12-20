# v4：正式视频必须完整走制作与监督流程

每部影片一个 run 目录。低层渲染器、混音工具、送审素材与试听不等于正式成片。生产入口渲染只产出 .unreviewed-… 候选；唯一正式交付路径是最后的 review --output 和 pipeline-delivery。不允许把后期草稿改名为 final 后跳过监督，也不反填从未发生的批准。

## 一部片的实际顺序

1. **开立 run、选题、剧本。** 用已确认来源或用户给定/允许拟定的原创主题；不为改编、返工捏造热榜。趋势选题保留观测时间、具体榜单/范围及参考网址。剧本库条目和编剧来源与故事因果表一并登记。
2. **风格选择、逐镜头分镜、独立预审。** 风格来自库时写明实际条目、参考出处、为什么适合该剧本，不照搬镜头、音乐和台词；原创风格写明原创依据。监督者不是创作者，审核因果、调度和镜头风险：每个关键交接、接触、对位、遮挡或回切都提前标注。
3. **逐场标乐、渲染底片、A/B/无乐试听。** 先写各段音乐为什么进入/退出；曲源许可、选定曲段、静默说明与实际音乐独立轨需可重放校验。试听前不得宣称实际听过。正式分镜和音画锁定后才登记最终混音候选。
4. **最终编码上的独立视觉复审。** 取得 MP4 的帧时间戳和实际画面；每个镜头看首中末、约每半秒的画面，各切点与标记动作前后看连续原生帧，细部另查看开始/中心/结束的原分辨率图像。检查画面布局、角色/道具位置和持握、脚地接触、遮挡、镜头连续、字幕。看不清则 uncertain，不能凭设计图、自审或抽一张帧说已通过。
5. **问题退回，改后重审。** 发现移位、穿插或错误构图写实际时间、对象、可见现象与修复办法；修复版从受影响阶段登记新版本，清除旧片下游所有通过记录。明确视觉失败的同一解码画面不能仅换封装、换文件名或重写报告来放行。改混音却改变任何解码画面或帧时间也会拦截，要求从画面阶段重新登记。
6. **真人听验、授权的 Astra 音画终审、正式导出。** 真人听作为真实署名记录，不用响度和人工听验测试夹具冒充；再由 GPT-6.3 Astra 通过真实 video_read 证据查最终混音 MP4。没有上传同意、没有可用模型/密钥、覆盖不全、结果不确定、任一阶段缺件，均停在未放行。只有该次正式导出文件可进入离线投稿包。程序不登录或投稿。

## CLI（需填入真正的工件与反馈）

以下命令用示例路径；不是现有三部样片的追认。JSON 摘要用 python -c 或 sha256sum 对实际文件计算。

```bash
R=out/new-film
E="$R/editorial"
python workflow.py pipeline-init --run-dir "$R" --producer producer-01 --brief brief.json
python workflow.py pipeline-stage --run-dir "$R" --stage topic --artifact topic.json
python workflow.py pipeline-stage --run-dir "$R" --stage script --artifact "$E/story.json"
python workflow.py pipeline-stage --run-dir "$R" --stage storyboard --artifact storyboard.json
python workflow.py pipeline-stage --run-dir "$R" --stage concept --artifact concept-review.json
python workflow.py pipeline-stage --run-dir "$R" --stage spotting --artifact "$E/music-plan.json"
python workflow.py render --run-dir "$R" --workdir "$R" --project path/to/trusted-project --draft-only
# 或：python workflow.py blender --run-dir "$R" --script trusted-scene.py --output "$R/film.mp4" --draft-only
# 对自有确定性渲染器，在已完成以上前置阶段后渲染；登记已执行的真实底片而非空计划。
# python workflow.py pipeline-stage --run-dir "$R" --stage picture --artifact "$R/picture.unreviewed.mp4"
# 完成 sound-lock、sound-audition 后实际听验，记录选择再执行：
python workflow.py sound-finalize --session "$R/sound-session" --music-stem "$E/music-stem.wav" --output "$R/mix.candidate.mp4"
python workflow.py editorial-preflight --story "$E/story.json" --music-plan "$E/music-plan.json" --music-stem "$E/music-stem.wav" --report "$E/editorial-report.json"
python workflow.py pipeline-stage --run-dir "$R" --stage mix --artifact "$R/mix.candidate.mp4" --editorial-session "$E"
python workflow.py visual-evidence --run-dir "$R" --directory "$R/frames-r1"
python workflow.py visual-review --run-dir "$R" --report visual-review-r1.json
python workflow.py pipeline-status --run-dir "$R"
# 只有认真听验并记录 E/listening.json，且明确获得这次 API 上传授权时：
python workflow.py review --run-dir "$R" --video "$R/mix.candidate.mp4" --editorial-session "$E" --allow-upload --output "$R/approved.mp4"
python workflow.py pipeline-delivery --run-dir "$R" --video "$R/approved.mp4"
```

对失败阶段用同样的登记命令加 --revise。画面重渲用 --revise-picture，确保生成新候选文件和新分轨；证据目录新建（如 frames-r2）。保留旧报告供复盘，不覆盖正式输出。历史版本会写入 workflow-run.json 的 history。单个 run 应由一个编排器串行写入；多人可并行看片，但不要同时改这一清单。

若用户**明确要求**私看待审片，才在当前已登记底片/候选上运行：
```bash
python workflow.py pipeline-draft-preview --run-dir "$R" --video "$R/mix.candidate.mp4" --output "$R/private-review.draft.mp4" --user-request-note "记录用户明确要求看片的原始依据"
```
它只作有标签的离线副本，不代表外部发送授权，不能作为正式交付/发布文件。没有明确请求，不跳过任何关卡发送。不得把模板预演、示例测试、完全解码和技术指标称为完整审片。

## JSON 工件形状

- **brief.json**：brief（事实上的用户任务）；**topic.json**：brief_sha256、choice、mode（original/ trend/ adaptation）。original 写 user_authorized:true 和真实 authorization_note；其他模式写 sources 数组（url、role），trend 加每源 observation、带时区 observed_at、scope，adaptation 加 rights_note。真实返工继续使用已批主题/合法底本。
- **story.json**：v3 的 beats、因果、伏笔与 turn 格式，增加 topic_sha256、script_library（entry_id、library_revision、basis）及 provenance。
- **provenance**：kind 为 human、astra_attested 或 astra_api，另填 evidence。后两者需要经确认的 model=gpt-6.3-astra；API 还要实际 response_id。只有真实执行才如实登记；不要将默认路由、未核验工具或人的工作改标 Astra。无法确认不填假凭据。
- **storyboard.json**：script_sha256、visual_style、style_selection（mode original 或 library、rationale、provenance；library 另需 style_id、library_revision、sources: [{url,observation}]；original 需 original_design_note），以及覆盖整条时间线的 shots。每镜头有 id、beat、start_s、end_s、camera、composition、continuity，contacts 是 [{id,time_s,expected,radius_s?}]。无关键接触时，contacts 为空并写 no_contacts_reason。确有可量化定位时，可加入 anchor: {object,x,y,tolerance}，坐标为最终原画幅中对象中心，范围 0–1，tolerance 为归一化欧氏距离。不是普适物体检测，也不能只检查这些标注。
- **concept-review.json**：reviewer、provenance、script_sha256、storyboard_sha256、verdict（pass/retake/uncertain）、causality、staging、risk_coverage、issues。issues 每项为 {severity:note/blocker/uncertain,category,start_s,end_s,observation,fix}。
- **music-plan.json**：v3 分窗/曲源格式加 storyboard_sha256。音乐分轨名 music-stem.wav，预检报告名 editorial-report.json。最终候选保留声轨凭证与片外署名；画面必须和当前 picture 完全相同。
- **visual-review JSON**：reviewer、provenance、evidence_sha256、video_sha256、storyboard_sha256、picture_revision_id、verdict、issues，以及和 visual-evidence.json 顺序一致的 groups。每组填 id、inspected_frames、inspected_native_frames，按实际看过的帧写。checks 是每类别到 {result,frame,observation,fix?} 的映射：shot 的 composition/object_position/text，cut 的 continuity/camera/object_position，contact 的 contact/occlusion/object_position。只有实际检查过的图像才引用；不清楚或没看到必须 uncertain，且写复查或修复办法。有 anchor 的组加 anchor_observed:{frame,visible,x,y}，看不到写 visible:false 与 reason。位移超容差，即使填写 pass 也会拦截。
- **listening.json**：见 [配乐审查手册](../skills/weekly-editorial-video/references/editorial-gates.md)，需要实际的同画面试听和最终音画听验，与最终成片和预检逐字节关联。

## 可证范围

运行记录验证流程顺序、当前工件指纹、阶段约束与回改失效，**不是审批的数字签名**。本地 reviewer 字符串或 provenance 声明不能独立证明人/模型实际参与，也不能阻止控制电脑的人篡改全部本地文件。部署项目要由编排器分别调用实际制作者和独立监督、保留真实凭据和证据，不允许制作者替监督代填。本地逐镜帧证据不是完整远程音画评审；一般物体跟踪、单帧漏错、艺术质量也不能靠校验清单保证。原生帧和轨道拦截只是下限；too small / occluded 均复查原片，必要时退回。若视频保存在外部目录，run 记录以相对路径记引用，归档需一并保留源文件；GitHub 上传的是源码而非生产清单、凭据、素材或密钥。

## 从原有选题、剧本库和风格库接入

- **趋势线**：先运行 collect，核对 collected.json 的 items 和来源窗口，在 build 前把参考片的已授权观察写入 references。用 build --provider astra 取得 editorial.json 和 production-plan.json；选择的题目须对应 selected_idea 的 id、evidence_ids/evidence 以及 collected.json 的实际条目。把选题标题、真实观察内容、来源和观测时间/口径填入 run 的 topic 文件。导入只有发布日期而未核实观测时间的条目，不能补造实时榜单观察。无需对纯改编或只修正上一版坐标重复搜热榜。
- **原作/改编线**：story-intake 或 adapt 写 story-review.json，取核验的 source（版本、原文链接、授权依据）作为 topic 的改编来源，取 script_id 作为剧本库条目。技法参考不是改编许可。原创已获授权的 brief 走 original 分支，不硬贴热门标签。
- **剧本与风格 Agent 的结构化工作**：把 script 和 plan 的时长、台词与镜头、story-review 的目标/行动/结果作为输入，用实际剧本 Agent 或编辑补写每节拍的 cause、turn、payoffs 与角色可见已知信息；不机械以上一场顺序代替真实因果。editorial.json 的 script.id 作 script_library.entry_id，版本可用该文件 SHA。原有模型可核验回执在 model_runs；使用实际 script/match 阶段的返回模型/response ID。selected_style.id、match.rationale、selected_style 的有时间点观察及 source_url 转入 style_selection。旧交接包只有已验证真实执行才写 astra_attested，demo fixture 不能转生产。
- **独立监督 Agent 如何接手**：编排者把准确的剧本因果表/分镜和对应摘要发送给非制作任务，依据 prompts/supervisor.md 要它返回 concept JSON。随后把 visual-evidence.json、实际接触/切点帧条、原分辨率帧及候选交给该独立角色，它应提供实际帧编号和事实观察，不可把初稿、技术报告、导演描述当审片。先运行 visual-review；失败则把时间/帧/对象的问题发给制作者，最早受影响阶段修，使用 --revise-picture 或相应 --revise，再登记全新混音及监督结果。
- 这些转换可由同一个外层编排器或人工填写；当前 CLI 自动运行已授权的收集、Astra 创作模式、渲染、声轨测量、帧提取、验收与放行校验，不会自动启动 ChatGPT/Codex 监督子任务、确认人耳试听、取得版权或替人批准 API 上传。缺少真实输入就停在状态单。分别编排制作和监督，不自动生成任何“通过”结论。

### 离线可运行演示（不会出正式片）

`python examples/pipeline-demo/run_fixture.py --workdir out/workflow-demo` 生成纯合成的前置工件、走实际主 CLI，并演示缺独立预审时渲染和正式交付均拦截。完整离线回归：`python -m unittest discover -s tests -p test_pipeline.py -v`，会在临时目录创建合成 MP4，测试实际解码、连续帧与原分辨率证据、错误位移、换图重审、缺人耳与 API 的真实阻断。唯一成功提升路径使用显式 stub 测试局部复制，不能作为真实 Astra 已启用或听审完成的证据。
