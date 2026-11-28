# 个人工作台（PWA · DailyWorkbench）

工作台负责显示项目进度、已确认的每日安排与既有资讯，并提供筛选和原文跳转。项目执行和知识处理留在负责项目；旧成果从原知识库访问。

零构建、Python 标准库后端、离线优先。2026-10-28 的内容与页面 AI 工具退役范围见 [ADR 0018](docs/adr/0018-retire-content-and-ai-tools.md)。

## 当前功能

| 页面 | 内容 |
|---|---|
| 今日 | 已确认每日安排；保留本地待办、专注计时、复盘、速记、收藏与常用入口 |
| 资讯 | 既有七个资讯源、历史日期、关键词/标签/来源筛选、原文与收藏；独立语义检索保留 |
| 项目进度 | 总览与独立项目 Tab；查看阶段、下一行动、阻塞、交付验证与来源，复制接续指令；工作台原作战板仅在本项目内折叠展示 |

收件箱、知识库、蒸馏库、模型管理、AI 副驾、资讯讲解/提炼/归档、捕获扩展、工作台 MCP 与知识库自动备份已退役。不是隐藏入口；相应运行实现与接口已移除。历史知识文件、沉淀索引、日志、浏览器存储、私有配置和云端数据不随退役清空。

## 本地运行

在仓库根运行（只监听本机）：

```powershell
python -m backend.server 8899
```

Windows 日常打开工作台使用 `scripts/start_workbench.cmd`，统一访问 `http://127.0.0.1:8899/index.html` 并打开工作台专用 Edge。入口按页面和项目接口核对已有服务，未运行时自动启动；端口被其他服务占用则明确阻止。用 `WB_PYTHON` 指定已有解释器，不自动安装依赖。`scripts/start_workbench.cmd --check-only` 只检查，不启动服务或浏览器。

启动器复用独立公共工具 1.0.0。按 `browser-launcher.local.json.example` 建立被忽略的本机位置配置，或通过当前进程的 `DEDICATED_BROWSER_HOME` 指定工具目录；缺失或版本不符时报告错误。专用 profile 为本项目 `.private/browser/edge`，保留系统缩放和后续用户缩放，不靠 CSS 改字号。新 profile 的本地数据与旧浏览器隔离，需通过页面原有 JSON 备份/恢复迁移速记、待办、收藏和入口；恢复前先保护目标已有数据。

仅静态浏览可运行 `python -m http.server 8080`；本机项目快照及后端接口需要完整后端。不要通过 `file://` 双击启动 ES Modules 页面。PWA 可安装；首次成功联网后，离线可读取缓存页面和最近成功数据，项目来源是否变化须恢复后端后核对。

## 数据与配置

- `data.json` 继续由既有资讯流水线生成，数据契约不变；源文件、历史资讯与自动化实现保留。
- 项目原记录由原项目维护，工作台读取登记项目的 `project-progress.local.json`，不维护第二份任务状态。每日安排仍在 Codex 中确认后保存。
- `workbench.local.json` 是本机配置，按 `workbench.local.json.example` 配置项目登记与独立资讯能力；旧私有键不自动删除，也不再被退役模块读取。
- 本地待办、复盘、收藏和入口仍在当前浏览器来源的 localStorage，保留已有 JSON 备份/恢复与 Markdown 导出。退役不会清空这些数据。
- `POST /api/refresh` 仍会重抓资讯并重建数据，与只读的“刷新进度”不同。本轮不调整它的既有行为，不声称本机调度已启用。

本地接口保留 `GET /api/projects`、`GET /api/daily-plan`、`GET /api/progress`，以及既有资讯检索、资讯刷新、使用埋点和作战板风险/偏离接口。`/api/models`、`/api/kb/*`、`/api/inbox/*`、`/api/chat`、`/api/agent` 均返回 404。

## 开发与验证

HTML/CSS/JS 直接运行，无构建步骤。改前端资产后运行：

```powershell
python bump_version.py
python check_all.py --check
```

页面走查按用户当前实际窗口尺寸验证受影响路径，不额外模拟设备。接口检查、离线与用户实际试用分别报告；程序通过不等于用户验收。

## 入口

- [项目约定](AGENTS.md)、[技术宪章](docs/TECH_CHARTER.md)、[文档规范](docs/文档规范.md)
- [全部项目文档](docs/README.md)、[更新日志](CHANGELOG.md)
- [项目进度收尾与每日安排指南](docs/guides/Codex项目进度-指南.md)
- [实施与验证原记录](.claude/plan/codex-project-progress.md)

旧设计、ADR 和任务批准原文作为历史证据保留；当前能力以本文、ADR 0018 与实际实现为准。
