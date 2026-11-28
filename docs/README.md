# 文档索引 · docs/ 现有文档一览

> 性质：**活文档 · 索引**。本文只回答「仓里有哪些文档、各是什么」。
>
> 📐 **「新文档该放哪、怎么命名、怎么写」的规则全在 [`文档规范.md`](文档规范.md)**（规则唯一真源）——本文不重复规则，只列索引。
> 🤖 新增 / 移动 / 删除文档后回来改本表；`python check_docs.py --check` 是 CI 硬门，漏改会红。
> ✍️ 每行描述**一句话、≤200 字符**：索引是路牌，不是摘要——详情属于文档自己。

---

## 治理（`docs/` 根）

| 文档 | 是什么 |
|---|---|
| [文档规范.md](文档规范.md) | **规则唯一真源**：分类树 / 命名词表（机器可解析）/ 决策表 / 文档生成五步 / 写作红线 / `check_docs.py` 四项门禁 |
| [TECH_CHARTER.md](TECH_CHARTER.md) | 技术宪章：北极星（零构建 · 依赖极简可撤回 · 本地起服务即可跑，ADR 0010 修订）与选型原则 |
| [版本管理规范.md](版本管理规范.md) | 版本 / commit / 「what 与思路落在哪」约定 |
| [开发测试规范.md](开发测试规范.md) | 最小测试先行：静态门→纯逻辑→单点接口→小样→全绿再全量；含坑点台账与**三档防护升级判据** |

---

## principles/ · 心法与方法论

| 文档 | 是什么 |
|---|---|
| [开发心法-多维思维总纲.md](principles/开发心法-多维思维总纲.md) | 宪章之上的心法：四顶帽子（产品/设计/工程/决策）× 何时戴 + 产品帽判据 |
| [AI时代程序员成长-心法.md](principles/AI时代程序员成长-心法.md) | AI 替你写代码之后人该长哪些肌肉：定价表 / 四杠杆 / 五转变 / AI 放大的坑 / 练习节律 |
| [产品思维-心法.md](principles/产品思维-心法.md) | 产品判断力怎么练：五根判断轴 + 平台采矿手册 + 可核实的真实案例卡 |

---

## adr/ · 决策记录（单向门才写）

| 文档 | 是什么 |
|---|---|
| [adr/](adr/) | 决策 / 理由 / 代价与重估条件；摘要以各 ADR 自身为准 |
| [四模块及关联工具退役](adr/0018-retire-content-and-ai-tools.md) | 当前职责、接口撤销及数据保留边界 |

---

## requirements/ · 需求

| 文档 | 是什么 |
|---|---|
| [requirements/README.md](requirements/README.md) | **需求总纲**：这个目录管什么 / 不管什么（与 CHANGELOG、ADR、plan 的分工）+ 怎么加一条 + 两条边界 |
| [需求台账.md](requirements/需求台账.md) | **需求现状单一真源**：一行一需求，含状态 / 落点 / 提出来源（编号与计数以文件为准） |
| [需求演进史.md](requirements/需求演进史.md) | **需求级变更时间线**：提出 / 改形态 / 砍 / 完成 / 推迟 / 约束，每条带 commit 或文档证据 |

---

## planning/ · 方向、进度、复盘

| 文档 | 是什么 |
|---|---|
| [知识飞轮-路线图.md](planning/知识飞轮-路线图.md) | 三层大脑模型 + 四阶段路线图（方向盘） |
| [项目总览-需求与进度.md](planning/项目总览-需求与进度.md) | 一页总账：需求 / 已完成 / 待优化 / 待完成 |
| [复盘-MVP闭环首跑.md](planning/复盘-MVP闭环首跑.md) | 蒸馏库 0→1 首张真实经验卡的里程碑复盘 |
| [复盘-dogfood冲刺-W1.md](planning/复盘-dogfood冲刺-W1.md) | 产品帽 dogfood 一周：每日日志 + 摩擦清单 + 三门筛选 → 决定下一个功能 |
| [复盘-dogfood冲刺-W2-W4.md](planning/复盘-dogfood冲刺-W2-W4.md) | **重开的那一份**：先解剖 W1 为何 0/7 回填，再给每日 3 分钟契约 + 周五 15 分钟仪式 + 四周门与放弃线 |
| [复盘-项目自评打分-2026-09.md](planning/复盘-项目自评打分-2026-09.md) | 用指南打的第一张卡：频率硬门**不过**→总分 0；含结果层对表、质量层真机重打、缺陷清单、下期事前目标 |
| [复盘-OpenCLI取数层接入.md](planning/复盘-OpenCLI取数层接入.md) | 把 OpenCLI 作可劣化取数层接入的里程碑复盘：执行步骤 / 优雅劣化实测 / 踩坑 / 可迁移心智模型 |

---

## design/ · 设计与评审

| 文档 | 是什么 |
|---|---|
| [今日极简任务-设计.md](design/今日极简任务-设计.md) | 今日页任务优先的已实施布局、删减范围与状态边界；批准与验证见原任务B007 |
| [三项目协作与统一管理-方案.md](design/三项目协作与统一管理-方案.md) | 三项目职责、76分设计评估、真实研究主线与试用减负条件 |
| [Codex多项目进度-设计.md](design/Codex多项目进度-设计.md) | 项目收尾快照、每日确认、只读汇总的业务图、接口与失效边界 |
| [界面设计准则.md](design/界面设计准则.md) | **本仓的 DESIGN.md**：设计系统 v7 索引 + 令牌健康度基线 + 效果图门禁 + 图标红线 + 新视图检查清单 |
| [运行时架构-数据流.md](design/运行时架构-数据流.md) | 一页架构总图（mermaid）：前端 ↔ 后端 ↔ data.json 契约 ↔ 三大脑 + 数据流 |
| [产品-IA评审.md](design/产品-IA评审.md) | 信息架构评审 + 收敛提案 |
| [工作台走查评审-v0.8.0.md](design/工作台走查评审-v0.8.0.md) | chrome-devtools 全链路走查 + 分层优化 backlog |
| [温故复用-设计.md](design/温故复用-设计.md) | 「今日温故卡」复用抓手设计（Leitner-lite） |
| [捕获收件箱-浏览器扩展-设计.md](design/捕获收件箱-浏览器扩展-设计.md) | 捕获环设计：选中摘录+感悟成对、扩展零站点解析、inbox.local.json 真源、API 优先+离线队列 |
| [知识库沉淀存储方案.md](design/知识库沉淀存储方案.md) | Obsidian 沉淀写入侧存储规范 |
| [资讯语义检索-设计.md](design/资讯语义检索-设计.md) | 资讯 enrich（摘要+标签+向量）→ Zilliz 语义检索：第一性原理 + 流程/时序图 + 契约 + 配置 + 回滚（ADR 0011） |
| [grok-cli-key边界-原理.md](design/grok-cli-key边界-原理.md) | grok-cli 第一性原理（大脑+手+循环）+「xAI key 卡在哪」：本地手免费、服务端 search_x 必须付费（ADR 0012） |
| [jev判断层-原理.md](design/jev判断层-原理.md) | 第三方 jev 全家桶（只会做选择题的判断层）：三种题型 + A真调/B模拟两路 + 「选中≠许可」等风险 + 原文未说明区 |
| [功能图解/图解-Codex多项目进度.md](design/功能图解/图解-Codex多项目进度.md) | 原记录、收尾快照、每日确认和只读展示的实现三图 |
| [功能图解/图解-页面驱动agent.md](design/功能图解/图解-页面驱动agent.md) | 单功能图解复盘**样板**：页面驱动 agent（ADR 0009）的架构切片 / 时序 / 业务流程三图 |

---

## guides/ · 操作指南

| 文档 | 是什么 |
|---|---|
| [Codex全局开发经验-指南.md](guides/Codex全局开发经验-指南.md) | 全局开发技能的提炼来源、使用入口、经验参考库及验证恢复说明 |
| [Codex项目进度-指南.md](guides/Codex项目进度-指南.md) | 共享收尾、快照输入、每日建议与确认、版本冲突及试用流程 |
| [业务功能开工-图先行指南.md](guides/业务功能开工-图先行指南.md) | **开工准则**：按不确定性分档，先思维导图捋业务 → 流程/时序图定思路 + 先定契约，再写码（软自检、图可抛） |
| [Codex项目迁移-指南.md](guides/Codex项目迁移-指南.md) | 项目级 Codex 配置迁移、跨机缺口与待交付核查、恢复步骤、信任操作及只读差异检查 |
| [功能图解复盘-指南.md](guides/功能图解复盘-指南.md) | 每个功能「一图三看」怎么写：何时写 + 三图规格（mermaid 起手式）+ 模板骨架 + 归位 `design/功能图解/` |
| [项目管理-操作指南.md](guides/项目管理-操作指南.md) | **执行层规则**：三层节拍（日/周/期）+ DoD 四款 + 完成度三定义 + 作战板五段用法 + `Refs:` 回指 + 本机制自身的放弃线 |
| [项目自评打分-指南.md](guides/项目自评打分-指南.md) | **资深式项目自评**：硬门→结果层→质量层→成本层，八列卡 + 1–5 锚点 + 证据等级 + 几何加权总分与置信带 + 作弊清单 |
| [judgment-practice操作指南.md](guides/judgment-practice操作指南.md) | 判断力刻意练习 skill 操作手册：何时用预测卡/决策日志 + 四分支步骤 + 节奏建议 |
| [模型管理模块操作指南.md](guides/模型管理模块操作指南.md) | 已退役；原模型管理操作留档 |
| [Supabase上线操作指南.md](guides/Supabase上线操作指南.md) | 已退役；原模型配置云存储操作留档 |
| [jev零成本上手-指南.md](guides/jev零成本上手-指南.md) | jev 零成本跑通第一次：真跑的命令与输出 + 三种报错样子 + B 模拟实测结果（官方 jev-decide 本机不可用的替代路径） |

---

## research/ · 选型与调研

| 文档 | 是什么 |
|---|---|
| [工具链-MCP与Skill地图.md](research/工具链-MCP与Skill地图.md) | 本项目用过的 MCP / Skill × 开发阶段 |
| [Skill选型账本.md](research/Skill选型账本.md) | 通用 Skill / MCP / SDD 选型账本 |
| [需求澄清工具选型.md](research/需求澄清工具选型.md) | 需求澄清工具对比账本 |
| [接入deepseekHarness-选型.md](research/接入deepseekHarness-选型.md) | 工作台作为工具接入 DeepSeek harness 的可行性：三条路径对比（bash / tool 插件 / MCP server）；**路径③已落地**（ADR 0008） |
| [蒸馏方法论-开源参考地图.md](research/蒸馏方法论-开源参考地图.md) | 蒸馏「知识工艺层」调研：三空白诊断 + fabric pattern 结构 + 打分 rubric + 提示词骨架 + 最小落地路径 |
| [cangjie-skill-深层分析与接入选型.md](research/cangjie-skill-深层分析与接入选型.md) | kangarooking/cangjie-skill（仓颉）深层分析：七阶段 RIA-TV++ / 三重验证四档 / 六维逐维对照 / 接入方式 / 风险与采纳表；2026-09-24 已装进 `.claude/skills/` |
| [视频取材skill-选型.md](research/视频取材skill-选型.md) | chubbyskills vs video-downloader 逐维对比：许可证 / 离线可跑 / 平台覆盖 / vendor 体量；推荐 chubbyskills，video-downloader 因无许可证不采纳；两者均未安装 |
| [AI协作思维模型24条-参考地图.md](research/AI协作思维模型24条-参考地图.md) | 外部资料（B 级来源）提炼：24 条四组清单 + 与本仓原则对照 + 采纳 4 条 / 不采纳 11 条及理由 |
| [AI反向提问10条-参考地图.md](research/AI反向提问10条-参考地图.md) | 外部手写卡片（不可溯源，够不上 B 级）提炼：实为「写给 AI 的回答契约」，逐条判定 5 真 / 4 半 / 1 无；**只存档未落地** |
| [AI编程规范-社区实践参考地图.md](research/AI编程规范-社区实践参考地图.md) | 社区怎么给 AI 立规范：五条共识 + 七个维度 + 各工具规则机制 + 争议 + 本仓对照（已有 5 项 / 候选 4 项 / 不采纳 3 项）；小红书没抓到 |

---

## reference/ · 参考与产物

| 文档 | 是什么 |
|---|---|
| [知识飞轮路线-思维导图.md](reference/知识飞轮路线-思维导图.md) | 路线图的思维导图形态（配套同名 `.opml`，可导入脑图工具） |
| [reference/supabase_schema.sql](reference/supabase_schema.sql) | Supabase 表结构 DDL |
| [reference/devhtml/](reference/devhtml/) | 生成的 html 产物：架构评审（`architecture-review/` 按日期留档）、产品评分卡、jev 原理图解与两张 archify 交互图、运行时架构交互版、各 archify 图等、hypit 小白图解（`hypit-explainer/` 含实操清单）；`.json` 为可重渲图源 |
| [效果图-今日极简任务-v1.html](reference/devhtml/效果图-今日极简任务-v1.html) | 今日极简任务候选，可切换五种状态及明暗，预览操作不读写真实数据 |
| [效果图-今日极简任务-v2.html](reference/devhtml/效果图-今日极简任务-v2.html) | 首页双栏精修候选v2.1，按色彩反馈突出蓝色主任务与暖色专注区；仅示例交互，待用户看图决定是否实施 |
| [reference/devhtml/last30days-learning/](reference/devhtml/last30days-learning/) | last30days-skill 考古式学习路线（六阶段 + v1 实跑 + 决策卡 + 仿写施工说明）与 5 张 archify 图（组成/流程/对话/数据变形/帖子一生，`.json` 为图源） |
| [reference/devhtml/distill-explainer/](reference/devhtml/distill-explainer/) | 内容蒸馏小白图解（explain-concept-plainly v2 提示词实跑产物）：md 配 mermaid + diagram-render 渲染的自包含 html |
