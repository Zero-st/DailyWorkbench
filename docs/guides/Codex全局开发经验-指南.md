# Codex 全局开发经验 · 提炼与使用指南

性质：本次经验提炼的来源对照、使用入口与交付说明。全局技能正文在用户技能目录维护，本文不保留方法正文副本。
日期：2026-10-17。范围：Codex 用户级技能；不修改 Claude 配置、全局 hooks 或信任设置。

## 1 · 资产与入口

本机安装根为 `C:/Users/Dell/.agents/skills/`。其他机器须另行安装这些用户技能，拉取本仓库不会自动获得它们。

| 资产 | 本次处理 | 使用入口 |
|---|---|---|
| `ai-coding-kickoff` | 补阶段判断、维护成本、可逆性与最小真实闭环 | 用户点名 `$ai-coding-kickoff`，仍仅手动调用 |
| `general-tdd` | 增外部集成与批量验证参考 | 测试设计或 `$general-tdd` |
| `general-writing-for-agents` | 补规则、索引与过程记录的分工，以及漂移处理 | Agent 文档任务或 `$general-writing-for-agents` |
| `general-project-delivery` | 新增任务拆解、进度核验与开发收尾 | `$general-project-delivery`，也支持相关任务自动选择 |
| `general-retro` | 新增开发复盘、经验维护与按需参考库 | `$general-retro`，也支持相关任务自动选择 |
| `general-ui-walkthrough` | 新增界面走查与交互复验 | `$general-ui-walkthrough`，也支持相关任务自动选择 |

新增技能均有 `SKILL.md`、`agents/openai.yaml` 及按需参考。既有技能调用策略保持原状。
本次未修改业务代码或前端资产，不涉及缓存版本更新。

## 2 · 如何使用

- 开工：`使用 $ai-coding-kickoff，把这个需求整理成可验收方案，沿用已经确认的决定。`
- 验收：`使用 $general-project-delivery，核对本次交付、验证和剩余缺口，沿用项目原记录。`
- 走查：`使用 $general-ui-walkthrough，只读复验这次受影响的界面，给出证据和未覆盖范围。`
- 沉淀：`使用 $general-retro，复盘本轮开发，在当前授权范围内补强已有技能与可复用经验。`

不需要每次串联全部技能。普通开发不强制写经验卡，也不因文案小改展开全站测试。
自动选择依赖宿主实际技能发现；新建会话中未显示时，先核对上述目录与入口，不能把文件存在等同于运行时已加载。

## 3 · 提炼来源对照

| 本项目来源 | 全局落点 |
|---|---|
| [开发心法](../principles/开发心法-多维思维总纲.md)、[技术宪章](../TECH_CHARTER.md) | 开工 SOP 的阶段、维护成本和可逆性判断 |
| [开发测试规范](../开发测试规范.md) §2、§3.2 | `general-tdd/references/integration-validation.md` |
| [文档规范](../文档规范.md)、[Agent 写作技能](../../.agents/skills/writing-for-agents/SKILL.md) | `general-writing-for-agents` 的文档治理补充 |
| [项目管理指南](项目管理-操作指南.md)、[当期作战板](../../.claude/plan/作战板-2026-09.md) | `general-project-delivery` 与经验 E02、E08 |
| [复盘技能](../../.agents/skills/retro/SKILL.md)、[坑点台账](../开发测试规范.md) | `general-retro`、维护规则及经验 E01—E08 |
| [项目走查技能](../../.agents/skills/chrome-walkthrough-flow/SKILL.md)、[自评复盘](../planning/复盘-项目自评打分-2026-09.md) | `general-ui-walkthrough` 与经验 E03、E04 |

全局参考库位于 `general-retro/references/lessons.md`。每条经验包含适用情境、观察证据、建议、限制、来源、复核日期和状态。
首批来源均为原项目材料复核，未重新运行历史事故；未把任何条目标为跨项目已复验。E05 保留待验证，E07 保留原文删除阈值分歧。

推广时未带入本仓目录、端口、页面枚举、数据契约、零构建要求或固定价值阈值。项目状态、配置和临时故障仍留原项目。
经验按复盘需求更新，条件成熟时补对应技能；不存在后台自动学习、全量聊天导入或每次开发强制采集。

## 4 · 验证与恢复

结构、相对链接、调用策略、项目绑定残留与场景审阅的实际结果，统一记录在 [实施记录](../../.claude/plan/global-experience-skills.md)。
静态场景审阅不等于独立模型行为测试，新会话发现效果与后续真实跨项目使用分别标记，不以结构校验代替。

三个既有技能的完整备份位于本机 `.agents/skill-backups/DailyWorkbench-experience-20261017-130707-2ff2cae4/`，在技能发现目录之外。
需要恢复时先比较现状与备份，只恢复本次变更；不覆盖之后的新修改，不将备份再放进技能发现目录制造重名。
新技能可单独移出发现目录撤回，不依赖删除项目业务文件或改变全局配置。
