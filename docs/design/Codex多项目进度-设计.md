# Codex 多项目进度设计

性质：当前契约与业务图。原两项目基线与实施证据见 `.claude/plan/codex-project-progress.md`。
三项目扩展见 [协作方案](三项目协作与统一管理-方案.md)，实施记录见 `.claude/plan/three-project-coordination.md`。
操作入口见 [指南](../guides/Codex项目进度-指南.md)，接口决策见 [ADR 0017](../adr/0017-project-progress-snapshots.md)。

## 业务边界

```mermaid
mindmap
  root((每天知道先做什么))
    用户
      本人
    三个协作项目
      工作台作战板
      研究数据抓取台账
      小红书原进度JSON
    项目事实
      目标与阶段
      交付与验收分开
      下一行动和阻塞
    每日决策
      本周目标与时间
      一主最多两备
      AI建议本人确认
    可信度
      原文哈希
      日期和更新时间
      离线显示缓存时间
```

## 数据流与失败分支

架构、时序与含失败分支的业务流程见 [功能图解](功能图解/图解-Codex多项目进度.md)。

## 契约

快照与计划格式、CLI 样例统一在指南维护。来源仅允许本机注册的项目内相对 `.md`/`.json` 文件；
JSON必须为合法UTF-8对象，哈希按原始字节计算。
页面接收项目 ID，不接收任意磁盘路径。快照不自动证明事实：Codex 必须读原文并标注来源。
`source` 引用配置中的文件，可附标题锚点；来源变动使快照待同步，相关计划同时待复核。

`GET /api/projects` 返回 `ok, fetchedAt, projects, errors`；项目包含 `id, name, hash, status, issues, snapshot`。
`GET /api/daily-plan` 返回 `ok, fetchedAt, today, hash, draftHash, plan, draft, issues`。
未配置返回空列表；坏项目不拖垮其他项目；损坏文件不伪装为零进度。
本机只读接口检查 Origin/Host，原始本地 JSON 与锁文件不经静态服务公开。

## 界面与验收

2026-10-30 用户确认两张静态预览后批准实施“总览＋项目 Tab”；
预览见 [总览](../reference/devhtml/walkthrough/screenshots/project-tabs-design-overview.png)
与 [项目详情](../reference/devhtml/walkthrough/screenshots/project-tabs-design-detail.png)。图中内容为示例，运行页面使用实际快照。

首次进入总览，内容项目保留登记顺序、DailyWorkbench 放在末位；展示项目阶段、首项行动、阻塞摘要、同步状态和快照时间。
项目 Tab 展示自己的完整阶段、目标、行动、阻塞、交付验证和来源；其余行动与证据默认折叠。
切换、刷新及暂离页面保留当前项目与阅读位置，数据不变时不重建内容；键盘方向键和 Home/End 可切换 Tab。
复制接续指令带项目 ID、来源、快照时间和建议/确认状态，只复制，不启动执行；来源位置是原项目内相对路径。
来源待同步与离线状态继续明确提示，不以“读取成功”推断项目刚刚推进或已经验收。
仅 DailyWorkbench 的 Tab 显示默认折叠的历史作战板；原有偏离/风险入口保留，不在走查中写入。
本轮只调整进度页，今日安排、资讯流程和本机登记不变。

沿用 `.card`、`.wrap/.col`、`.pg-st`、`.pg-table`、`.pg-dim`，不引入视觉语言或布局骨架。
效果图见 [HTML](../reference/devhtml/效果图-多项目进度-v1.html)，页面示例明确标为演示。
项目总览为进度页入口，工作台原详情归属其项目 Tab；今日摘要展示已确认主任务、备选与独立草案。
日期使用 Asia/Shanghai；旧计划保留日期；过期和离线提示可同时出现。

测试覆盖带证据的交付、来源变化、路径逃逸、坏输入、并发与版本冲突、确认边界、跨日、HTTP 只读边界，
以及浏览器文本转义、缓存时间、刷新、明暗主题。首四个实际使用日的指标和真实研究在交付后记录，不预填。
