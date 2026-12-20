# Blender 3D 制作分支

这是用于有相机、灯光和立体场景的镜头的真实 Blender 分支，不是把网页截图冒充 3D。创作侧用 GPT‑6.3 Astra 设计故事、镜头和场景脚本；Blender 和 FFmpeg 是制作软件，不调用任何其他模型。样例本身是固定的技术验收场景，不代表会自动把任意剧本转成三维表演。

| 目标 | 使用 |
|---|---|
| 插画、界面动效、字幕、音画剪辑 | HyperFrames |
| 真实三维模型、摄影机运镜、空间变化 | Blender |
| 混合制作 | 先用 Blender 导出 3D 镜头，作为本地视频素材放进 HyperFrames 时间轴，统一字幕、节奏和总混音 |

要求 Blender 4.x、FFmpeg/ffprobe、Python 3.10+。在装好工具的电脑上：

```sh
python production/blender_render.py --demo --output out/three-knocks.mp4
python production/blender_render.py --blend my-scene.blend --audio licensed-score.wav --output out/scene.mp4
python production/blender_render.py --script vetted-scene.py --output out/scene.mp4
```

- 演示是 4 秒原创低多边形信号接收器，包含 3D 摄影机运镜、三次信号变化和本地原创简短音轨。场景通过 Blender 4.x 的 Workbench 渲染；工作机需要对应的 OpenGL 驱动或软件实现。需要真实灯光和材质时可在场景中选用 EEVEE/Cycles，也可用本工具 `--engine` 明确覆盖；Cycles 使用 CPU，速度依硬件和采样数而变。
- 只接收你审核、信任的本地 bpy 脚本或场景文件。不要把抓来的脚本或模型输出未经审阅就执行。`--disable-autoexec` 会关闭 .blend 文件的自动执行；`--script` 指定的文件则会显式执行，**它不是安全沙箱**。本工具不会从网上获取或运行资产。
- 场景提供激活相机、帧起止、帧率、分辨率。它使用场景本身而不是 .blend 中的视频剪辑器序列。需使用模型贴图等外部资源时先检查是否打包进 .blend、素材授权和路径可用性。场景脚本负责建场、设帧和关键帧，但不要另行启动渲染或覆盖全局 CLI 参数。
- Blender 批量输出逐帧 PNG；FFmpeg 把帧编码为 H.264 MP4，任选一个本地授权音轨编码为 AAC（不足补静音，过长截断）。出片前用 ffprobe 查帧数、画幅、时长和音轨，并完整解码一次。没有声音素材时视频可无音频，内建 demo 除外；可用 `--mute-demo` 关闭它的音轨。不开动播放器、也不发布。
- 默认限制 3000 帧、最长边 2560 像素、每个子进程 900 秒，可用 `--max-frames`、`--max-side`、`--timeout` 调整。4 秒样片之外，推荐先只渲染短段审片，再渲染整镜头。运行工具时需要给临时 PNG 留出磁盘空间。
