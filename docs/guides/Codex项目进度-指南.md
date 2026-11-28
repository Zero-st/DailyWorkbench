# Codex 项目进度指南

性质：DailyWorkbench、研究数据抓取、小红书研究共用的收尾与每日规划协议。日常以本指南为准；设计见 [设计](../design/Codex多项目进度-设计.md)。
本指南由 DailyWorkbench 维护，其他项目只放入口指针。实施状态见[项目原任务](../../.claude/plan/codex-project-progress.md)，真实使用反馈见下文“失败处理与试用”。
项目术语见[领域术语表](../../CONTEXT.md)；字段与命令约束以本指南为准。

## 何时执行

项目有实质推进、交付、阻塞变化时：先按该项目规则更新原作战板或台账，再生成快照。
纯问答、无变化或只提出未批准方案时不为打卡重写状态。计划模式遵守只读限制，离开计划模式后再补落盘。
本协议是 Codex 收尾约定，不是监听全部聊天的后台服务；漏跑会显示旧更新时间或待同步。

三项目职责、执行顺序与减负条件见 [协作方案](../design/三项目协作与统一管理-方案.md)。
每周一个共同主目标，承诺合计最多五条；仅把本周选中的内容研究排入每日安排。
专题由小红书项目负责，媒体项目提供转写支持；同一样本共用证据，不重复计承诺。

在 DailyWorkbench 聊天中收到“安排今天”时走每日规划，不启动项目任务。
其他项目收尾只更新自己的原记录和快照，不发送消息到其他聊天。

## 本机配置与读取

在工作台根目录的 `workbench.local.json` 中添加 `projects` 数组；保留其余已有键。
每项包含 `id`（小写字母数字和连字符）、`name`、`root`（本机绝对目录）、`sources`（项目内 Markdown/JSON 相对路径数组）。
环境变量 `WB_PROJECTS` 可用 JSON 数组覆盖；后端启动时读取配置，改配置后重启后端。
路径从本机配置或当前项目根取得，不把机器盘符复制到共享业务代码。

```json
{
  "projects": [
    {"id": "dailyworkbench", "name": "DailyWorkbench", "root": "/absolute/project/root",
     "sources": [".claude/plan/作战板-2026-09.md", "docs/requirements/需求台账.md"]}
  ]
}
```

上例目录是示意；本机填真实目录。项目根目录需存在，来源只允许配置内的 `.md`/`.json`，不能逃出项目根。
JSON要求UTF-8且顶层为对象；格式损坏报告具体来源，不把坏数据当作空进度。
小红书 `plans/项目进度.json` 继续负责当前状态、优先级与依赖；实施记录保存详细证据。
本机项目ID为 `xiaohongshu-research`，快照不回写或迁移原看板数据。
运行命令时工作目录为 DailyWorkbench 根；其他项目先从本机登记确认工作台位置，再用 `Set-Location` 切换。
默认只读命令：

```powershell
python -m backend.pipeline.project_progress list
python -m backend.pipeline.project_progress inspect dailyworkbench
python -m backend.pipeline.project_progress plan
```

`inspect` 返回快照 `hash` 与所有来源的 `path/hash`。首次不存在时目标版本为字符串 `missing`。
这些命令不会调用模型、抓取视频、下载依赖、提交或推送。

## 项目收尾：先原件，再快照

1. 读原项目的 AGENTS、台账和任务记录，核对本轮事实，按其规则更新原件。未验收保持未验收；本仓未提交时不勾 DoD 完成。
2. 运行 `inspect <id>`，随后完整读取登记的原记录。来源变化后重新 inspect 和阅读；不拿旧摘要配新哈希。
3. 整理输入 JSON；`sources` 原样带上 inspect 的清单。每条交付、行动和阻塞引用登记文件，可附 `#标题锚点`。
4. 先运行校验保存命令，`--expected` 带 inspect 的目标 hash；成功才报告已同步。失败保留原件，不循环覆盖。

快照输入的最小结构如下（`sources` 用真实 inspect 清单替换，哈希不是人工编造）：

```json
{
  "goal": "可靠完成真实样本验证",
  "phase": "接口交付后待验收",
  "sources": [],
  "deliveries": [{"title": "本地媒体接口", "state": "delivered",
    "verification": "离线检查已通过；真实样本和用户验收未完成", "source": "plans/README.md"}],
  "nextActions": [{"id": "real-sample", "title": "准备一个真实本地样本并验证",
    "state": "suggested", "source": "plans/README.md", "deadline": null, "minutes": null}],
  "blockers": [],
  "completion": null
}
```

`goal/phase/verification/deadline/minutes` 未知用 `null`；清单可为空。行动 `id` 保持稳定。
`delivered` 表示已交付，`verified` 表示已验收且必须有验证说明；它们都需要来源引用。
下一行动 `suggested` 是建议，`confirmed` 必须有原记录中的批准依据，不能从聊天设想推断。
分钟数是估计，无法估计留空；日期用 `YYYY-MM-DD`，不从历史计划推造新的截止日。
明确分母时 `completion` 可为 `{"done":2,"total":6,"basis":"当期出口门禁","source":"原记录.md"}`。

输入临时文件使用 `project-progress-input.local.json`；两个项目都忽略快照和输入文件：

```powershell
python -m backend.pipeline.project_progress snapshot dailyworkbench --input project-progress-input.local.json --expected missing
```

`missing` 仅首次使用；之后使用最新 inspect hash。`version/projectId/generatedAt` 由程序填写。
快照固定写到登记项目根的 `project-progress.local.json`，不回写原文、替人验收或读 Git 猜完成度。

## 安排今天：建议与确认分开

1. 读取 `list` 和 `plan`，来源待同步时先读原文并更新快照。每周主目标与今日可用时间缺失时向用户询问，不擅自填数。
   同时核对依赖、阻塞与材料条件；程序校验版本与时间，不自动判定跨项目依赖满足。
2. 用本周主目标、明确期限、阻塞依赖、可用时间依次比较，提出一件主任务与最多两件备选，并给出理由。备选不计当天承诺。
3. 行动必须引用现有快照中的 ID；需缩小行动时先在原任务中记录新的行动，再更新快照。主行动已估算时间超过可用时间时不能保存。
   行动应能独立验收，如确认样本、取得媒体或全文阅读；不把整个研究每天原样顺延。
4. 保存草案，展示完整的日期、目标、时间、主任务、备选和理由；停在等待用户决定的状态。用户批准功能实现不等于批准每日安排。
5. 只有用户明确确认这份草案后，才带所确认的草案 hash 和现有确认计划 hash 执行 `confirm`。有修改则重新展示新草案再确认。

草案输入：

```json
{
  "date": "2026-10-15", "weeklyGoal": "用户选定的本周目标", "availableMinutes": 60,
  "main": {"projectId": "dailyworkbench", "actionId": "existing-action-id",
    "snapshotHash": "从 list 返回的 hash", "reason": "对应目标、期限、阻塞和时间的实际理由"},
  "alternatives": []
}
```

日期使用当天 Asia/Shanghai，行动与 hash 使用实际值。以下为命令形状，hash 参数需替换：

```powershell
python -m backend.pipeline.project_progress draft --input daily-plan-input.local.json --expected missing
python -m backend.pipeline.project_progress plan
python -m backend.pipeline.project_progress confirm --draft-hash <所确认草案的hash> --expected <当前确认计划hash或missing>
```

草案保存为工作台根的 `daily-plan-draft.local.json`，确认计划为 `daily-plan.local.json`。
命令确认边界依赖助手遵守用户授权，程序不能判断一句用户回复是否真的批准；本指南明确约束调用时机。
确认再次检查来源、新快照、日期、草案和计划版本。草案不覆盖确认计划；旧日期显示旧日期，不自动顺延。

## 失败处理与试用

进度页使用总览与独立项目 Tab：总览比较阶段、首项行动与阻塞摘要，详情沿快照顺序展示行动并保留全部阻塞。
其余行动、交付与验证、来源文件按需展开；历史作战板只在 DailyWorkbench 内折叠展示。
复制接续指令后回原项目自行发送；复制原记录位置得到项目内相对路径，不接收任意磁盘路径或自动启动任务。
快照时间与最近读取时间分别展示，刷新不会生成快照、改写来源或执行任务。
后端不可用时标注“缓存 · 待核对”；来源一致只表示登记原记录匹配，不替代事实与验收核对。

- `source_changed/source_unavailable`：核对提示的原文件；修复或更新原记录后重新阅读生成。页面保持“待同步”。
- `version_conflict/snapshot_version_conflict`：有人已修改，重新读取并合并判断；不盲目替换最新 hash 重试。
- `write_locked`：等另一写入结束后重读。进程意外退出留下 `.local.json.lock` 时，确认没有写入进程后，仅删除提示目标对应的锁文件再读版本；不批量清理目录。
- JSON 损坏：原文不受影响；inspect 可取坏快照的内容 hash 后重建。计划损坏时重新提议并由用户确认，不自动确认。
- 页面后端不可用：显示最后成功缓存及时间，并标明无法核对当前来源。恢复后刷新，不自动执行任务。
- 换期时更新本机 sources；旧清单与快照不一致会显式报错，读新一期原文后重建。

三项目试用按首四个实际使用日记录，不承诺日历截止。目标和时间已知、来源同步后，一分钟内选定主任务。
实际使用反馈写入[三项目协作原记录的“实际记录”](../../.claude/plan/three-project-coordination.md#实际记录)：记录真实日期、选定任务耗时、真实研究交付、看板是否帮助发现遗漏/解除阻塞/调整下一步，以及收尾耗时和漏更新。未测项目注明“未测”，不估填或预先勾选。
连续三次收尾超过三分钟或反复漏更新时，先减少重复摘要和派生视图。XMind仅在阶段、方向或重要决定变化时更新。
持续无帮助则退回简单项目列表与每日安排；扩大项目、自动调度或接入聊天取数另行讨论。
