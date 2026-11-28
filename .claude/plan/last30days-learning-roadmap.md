# 小白用 Claude Code 学透 last30days-skill 并仿写 last7days-cn

## Context

用户想知道：一个不懂技术的人，怎样借助 Claude Code 把 `mvanhorn/last30days-skill` 学懂、拆开、真正掌握，最后照着写出自己的项目。已定：**本次产出 = 学习路线图 + 带跑第 1、2 阶段**；**仿写目标 = 独立的小 skill `last7days-cn`**（第 5 阶段只写成路线图里的施工说明，这次不动手写代码）。

已核实的事实（只读 curl 拉原文，2026-09-28）：
- 仓库 MIT 许可，63K 星，1268 次提交，最新 v3.2.0。当前版本体量巨大：`lib/pipeline.py` 245KB、`SKILL.md` 258KB、40+ 数据源、262 个测试文件。**小白直接读这个版本必然劝退。**
- **初始提交 `5ca4829`（2026-01-23）只有 31 个文件、116KB**：只接 Reddit+X 两个源，13 个 lib 模块各管一件事，带 `SPEC.md`（规格）+ `TASKS.md`（全打勾的任务清单）+ `fixtures/`（假数据）+ 7 个测试，有 `--mock` 开关不用 API key 就能跑，HTTP 只用 Python 标准库。**这就是作者"先写规格→列任务→让 AI 实现"的原始施工图，也是本方案的核心抓手。**
- `docs/how-search-works.md` 讲的是早期架构（Reddit/X 并行→合并→规范化→过滤→打分→去重→输出），可以当 v1 的说明书。`CONCEPTS.md` 是 v3 的术语表，第 4 阶段用。

## 方法论（路线图正文，也是对用户问题的回答）

主线是**考古式学习**：不读最新版，从第一次提交开始学，再顺着提交历史看它怎么长大，最后按作者的原始流程仿写一个。每个阶段都有**看得见的过关标准**（不是"感觉懂了"）。

| 阶段 | 做什么 | 对 Claude Code 说什么（示例话术） | 过关标准 |
|---|---|---|---|
| 0 讲明白 | 用 devmd 九问模板 `devTools/prompts/writing/explain-github-repo.md` 讲 HEAD 版 README | "按九问模板讲这个仓库，读者是零基础" | 能用三句话跟别人讲清"它是什么、为什么要它、什么时候别用" |
| 1 跑起来 | 克隆后切到 `5ca4829`，跑 `--mock` 和测试 | "带我在 mock 模式跑通，逐行解释命令和输出" | 自己敲出报告；能指出每段输出来自哪个文件 |
| 2 画地图 | 让 CC 读 v1 源码画数据流图，给 13 个模块各写一句话 | "画出一个话题从输入到报告经过的每一站" | 不看图能默画出 7 站流水线 |
| 3 逐模块精读 | 按 schema→dates→score→dedupe→normalize→render→http→openai_reddit/xai_x→主脚本 的顺序读；每个模块做三件事：生活比喻、输入输出、**故意改坏一处看哪个测试变红** | "讲 score.py；然后帮我把新鲜度权重改大，预测哪个测试会挂，再跑一遍验证" | 每个模块能答一道费曼判断题；改坏能预测到哪个测试会挂 |
| 4 看演化 | 挑约 5 个关键节点（免 key 的 Reddit、Bird 版 X、pipeline 拆分、planner、entity grounding），配合 `CONCEPTS.md` 和 `docs/solutions/`，**只问为什么变复杂，不读代码** | "从 v1 到 v3，每次大改解决了什么真实问题？" | 能说出三处"加复杂度的理由"和它的代价 |
| 5 仿写 last7days-cn | 照 v1 流程：自己先写 `SPEC.md`、`TASKS.md` → 先做 fixtures+mock → 一个模块写一个测试（tdd skill）→ 接免费免 key 的源（HN Algolia / GitHub search / V2EX 公开 API，**接前核对原文 API 文档**）→ 包装成 skill（skill-creator） | "这是我的 SPEC，按 TASKS 一次只做一个模块，先写测试" | mock 跑通、测试全绿、真实源跑出一份 7 天简报 |

贯穿全程的纪律（写进路线图）：CC 每次只戴一顶帽子（讲 / 跑 / 改），命令先讲清再执行；不懂的词当场让它解释；每阶段结束让 CC 出 3 道判断题自测。

## 本次执行步骤

1. **开作战板**：打开当期 `.claude/plan/作战板-<期>.md`，这件事属于计划外，在 §⑤ 记一行。
2. **克隆 v1**（第 1 阶段实跑）：`git clone --filter=blob:none` 到 `"/home/dev_st/桌面/comtools/tmp/last30days-skill"`（不拉大媒体文件），再 `git checkout 5ca4829`。
3. **mock 跑通 + 跑测试**：用 anaconda python 跑 `scripts/last30days.py "claude code" --mock --emit=compact`（还有 `--emit=md`），再跑 `-m pytest tests`（v1 如果不是 pytest 风格就改用 `unittest discover`）。把真实输出摘进路线图的"你会看到什么"一节；报错就如实记下来，按报错改进路线图。
4. **第 2 阶段实做**：读 v1 的 13 个 lib 模块和主脚本（体量小，直接读），产出：
   - 一张数据流图（mermaid，按真实调用顺序画，站名对应真实文件名）
   - 模块一句话表（模块 → 管什么 → 生活比喻 → 对应测试文件）
   - 第 3 阶段的推荐阅读顺序，外加每个模块一个"改坏实验"
5. **写路线图页面**：先加载 `artifact-design` skill，页面写到 `docs/reference/devhtml/last30days-learning/last30days-小白学习路线-2026-09-28.html`（按记忆里的 artifact-html-path 约定；落位前先对一遍 `docs/文档规范.md`，落位后在 `docs/README.md` 加一行索引）。页面内容：三句话讲明白 → 为什么从 v1 学 → 六阶段表（话术 + 过关标准）→ 第 1 阶段实跑记录 → 第 2 阶段地图和模块表 → 第 5 阶段 last7days-cn 施工说明（SPEC 骨架草稿 + 候选免费源 + 许可证提醒：MIT 仿写需保留署名/来源说明）。
6. **页面预检**：按记忆里的 artifact-html-preflight 查 doctype/viewport、grid 子项 `min-width:0`，截桌面浅色、桌面深色、手机三张图核对。发布一次 Artifact 给链接，**以仓内文件为准**。
7. **收尾**：`python check_docs.py`，Stop hook 跑 `check_all.py` 必须全绿；把本计划复制到 `.claude/plan/last30days-learning-roadmap.md`；写一条 project 记忆（路线图位置、v1 sha、下一步从第 3 阶段继续）。这次不改 css/js/index.html，不用 bump_version。**不提交**，除非用户要求。

## 可复用的现有资产

- 九问讲仓库模板：`/home/dev_st/mtools/devmd/devTools/prompts/writing/explain-github-repo.md`（第 0 阶段）
- 讲概念 v2 提示词（七问 / 费曼判断题）：devmd 里的 `explain-concept-plainly`（第 3 阶段判断题的格式）
- 先例产物形态：`docs/reference/devhtml/hypit-explainer/`（小白图解 HTML + 实操清单 md）
- skill：`tdd`、`skill-creator`（第 5 阶段）、`diagram-render` / mermaid MCP（第 2 阶段画图）

## 验证

- mock 命令退出码为 0，并输出报告；测试通过数如实写进页面（失败也照写）
- 数据流图上每一站都能在 v1 源码里找到对应的函数调用（按 `last30days.py` 里的 `run_research` 调用顺序逐站核对）
- `check_docs.py` 和 `check_all.py` 全绿
- 页面三张截图没有溢出、深色模式下文字可读
