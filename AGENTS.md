# DailyWorkbench · Codex 项目约定

本文件适配自 `CLAUDE.md`。Claude 原配置保留；Codex 技能在 `.agents/skills/`，收尾 hook 在 `.codex/hooks.json`。使用与维护见 `docs/guides/Codex项目迁移-指南.md`。

## 开工指针

1. **文档归位**：`docs/文档规范.md` 是规则唯一真源。新增、移动文档后补 `docs/README.md` 索引；其他入口只放指针。
2. **工程红线**：读 `docs/TECH_CHARTER.md`。保持零构建、依赖极简可撤回、离线优先；改 `data.json` 契约或引入构建步骤先写 ADR。
3. **动前端**：读 `docs/design/界面设计准则.md`。新视觉语言、组件类或布局骨架先出 HTML 效果图过目；沿用现成类的小改免图。设计规则以该文档为准。
4. **业务开工**：按 `docs/guides/业务功能开工-图先行指南.md` 分档、先定契约；非免图档同步 `docs/requirements/` 台账与演进史。收尾参照 `docs/guides/功能图解复盘-指南.md`。
5. **前端资产**：改 `css/`、`js/`、`index.html` 或 `sw.js` 后跑 `python bump_version.py`。
6. **统一门禁**：`python check_all.py --check` 是检查清单唯一真源，提交与实现收尾使用同一份；不在这里重新枚举检查项。Codex Stop hook 调用它，启用需项目及 hook 已被信任。失败或未验证如实报告，不能当作通过。
7. **踩坑登记**：按 `docs/开发测试规范.md` §3.1 维护复发计数，达到 §3.0 判据就升级门禁；已毕业条目压缩归位，不另建坑点副本。
8. **心法**：读 `docs/principles/开发心法-多维思维总纲.md`，按当前阶段区分产品、设计、工程与决策工作。
9. **作战板**：先开 `.claude/plan/作战板-<期>.md`，完成按 DoD 勾选，计划外工作记 §⑤。规则在 `docs/guides/项目管理-操作指南.md`。

`.claude/plan/` 名称沿用历史，也供 Codex 使用；计划、作战板、需求记录及判断练习数据共用原件，不另建第二套进度或记忆。

## 仓库与开发

- **项目进度收尾 / 安排今天**：有实质推进、交付或阻塞变化时，以及用户说“安排今天”时，读取 [Codex 项目进度指南](docs/guides/Codex项目进度-指南.md)。先更新原记录，再同步快照；每日安排经用户明确确认后保存。

- `index.html`、`js/`、`css/`、`icons/` 为零构建 PWA；`backend/` 为可选 Python 标准库后端；`scripts/` 为辅助脚本。当前页面为今日、资讯、项目进度。内容处理、页面 AI、捕获扩展与工作台 MCP 已按 ADR 0018 退役；旧 `extension/`、`lite/`、`mobile/`、`twa/` 不作为开发入口。
- 静态服务：`python -m http.server 8080`；完整后端：`python -m backend.server 8080`，保持绑定 `127.0.0.1`。
- 本机日常打开工作台统一使用 `scripts/start_workbench.cmd`：核对或启动 8899 后端，再打开工作台独立 profile 的 Edge；公共工具位置按 `browser-launcher.local.json.example` 配置。只读诊断加 `--check-only`，缺失依赖或端口冲突明确报告。
- HTML/CSS/JS 两空格，Python 四空格；JS 使用 ES modules 与 JSDoc，遵循现有必要的全局桥；Python 模块与根级 `test_*.py` 用 snake_case。
- 前端改动手动验证受影响视图；Service Worker 改动包含离线验证。测试纪律和检查修法见 `docs/开发测试规范.md` 与统一门禁输出。
- 保留用户已有改动。提交使用 `type(scope): summary`，可用中文；发布与架构变更按已有规范更新 CHANGELOG 和文档。PR 提供验证证据，UI 变更附截图。
- 不提交私有配置、凭据或运行时日志；本机配置参考 `workbench.local.json.example`。

## Codex 技能与维护

- 按任务选用 `.agents/skills/<name>/SKILL.md`，先读入口，按需读其资源；不假定存在 Claude 的 Skill、Task 或 AskUserQuestion 工具。显式调用用 `$skill-name`。
- 原手动触发技能由 `agents/openai.yaml` 保留策略。子代理不可用时，按技能的降级流程执行，不通过创建新聊天代替子代理。
- `.claude/` 是迁移来源，`.agents/` 与 `.codex/` 是独立适配副本；源变化后运行 `python scripts/check_codex_migration.py`，人工审阅差异再更新，不能整包覆盖适配结果。
