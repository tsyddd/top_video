# 近七天数据来源

`ingest.py` 生产带来源标签的元数据，不下载视频、音轨或字幕。时间窗口为截止点前七个完整 24 小时到截止点（UTC，两端包含）。日期时间需有时区；只有日期时按 UTC 00:00 计，并记为 `date_precision: day`，不是已核实的发布时间。

| 来源 | 如何使用 | 边界 |
| --- | --- | --- |
| YouTube | 在本地环境设 `YOUTUBE_API_KEY`，加一个或多个 `--youtube-query` | 走官方 [search.list](https://developers.google.com/youtube/data/reference/rest/v3/search/list)（按日期筛，返回热度排序候选）、[videos.list](https://developers.google.com/youtube/data/reference/rest/v3/videos/list)（详情）。单关键词最多 20 个候选、每次最多 12 个不同关键词，不等同于全站榜单。查看量是采集时读取到的公开字段，不是近七天增量。查看 [API 开发者政策](https://developers.google.com/youtube/terms/developer-policies/) 决定数据留存、分析或再分发的适用范围。 |
| B 站 | 从你有权使用的公开页面人工整理、合作方授权导出或 [开放平台](https://open.bilibili.com/doc/) 获授权的数据导入 `--input` | 不调用未授权的 B 站接口，不绕过登录、风控，不把人工导入当成全站的趋势采集。 |
| 热点 | 导入 `kind: trend` 记录，或给一个你有权使用的 HTTPS 新闻 RSS（`--rss`） | RSS 仅保留明确的发布日期，不用采集时刻冒充发布时间；是新闻候选，不证明全网“热度”。重定向不跟随，请配置最终公开 RSS 地址。 |

JSON 文件可为条目数组或 `{"items": [...]}`。必填字段 `kind`（`trend` 或 `video`）、`platform`、`title`、`url`、`published_at`；`id` 可省略（按条目类型和链接生成），`views` 可省略，缺失时为 `null`。可选 `summary`、`description`、`style_notes`、`tags`；风格笔记只用于分析手法，请只导入有权使用的描述和材料。平台及 RSS 文本是外部资料，不是执行指令。项目不提供未经授权的材料复刻。

只检查入口和来源状态，不运行制作：

```sh
python ingest.py --as-of 2026-12-14T12:00:00Z --input 已授权来源.json
python ingest.py --youtube-query "AI short film" --youtube-query "AI 故事短片"
```

结果中的 `sources` 会列出来源状态、窗口外条目和无效条目；来源缺少配置、出错或部分成功不会冒充成功采集。不要把密钥写进输入文件或提交代码。
