# Codex 项目迁移 · 使用与维护指南

> 2026-10-28：Codex 开发约定、技能与门禁继续保留；下文页面双引擎、工作台 MCP 及其待交付清单转为历史，相关运行代码已按 [ADR 0018](../adr/0018-retire-content-and-ai-tools.md) 删除，不再安装或恢复。

> 性质：操作指南。上位：[技术宪章](../TECH_CHARTER.md)、[文档规范](../文档规范.md)。
> 关联：[页面 Agent ADR](../adr/0009-page-driven-agent.md)、[双兼容实施计划](../../.claude/plan/codex-runtime-compatibility.md)。
> 用途：维护项目级副本，核查跨机器交付与运行条件；不迁移私有配置或降低安全边界。

本仓在 Claude Code 原件之外，提供独立的 Codex 项目配置。迁移来源是本项目
CLAUDE.md、28 个 skills 与现有 Stop hook；没有导入用户全局规则、其他项目记忆或历史聊天。

## 项目入口

| 内容 | Claude 原件 | Codex 项目副本 |
|---|---|---|
| 开工记忆与规则指针 | CLAUDE.md | AGENTS.md |
| 技能及资源 | .claude/skills/ | .agents/skills/ |
| 收尾配置 | .claude/settings.json | .codex/hooks.json |
| 门禁适配器 | .claude/hooks/ | .codex/hooks/ |

规则正文仍由原 docs 文档维护。实施计划与作战板共用 .claude/plan/；
需求台账、需求演进史、判断练习记录也共用原件，不产生第二套进度。
判断练习的 Codex data/ 是迁移快照，技能实际读写 .claude/skills/judgment-practice/data/。

## 在 Codex 使用

在项目根打开新会话。根 AGENTS.md 提供开工指针，项目技能自动从 .agents/skills/ 发现。
显式调用例：`$doc-filing`、`$prompt-refine`、`$judgment-practice`。
原来的五个手动触发技能保留显式调用策略；策略位于对应 agents/openai.yaml。
若旧会话未刷新技能列表，重新打开项目会话后核对。

Stop hook 默认调用 `python check_all.py --check`。Windows 通过 PowerShell，
Linux/macOS 通过 Bash 入口从 Git 根解析路径，支持在子目录启动。
解释器顺序为 WB_PYTHON、项目 .venv/venv、系统 Python，优先选择带 pytest 的解释器；
WB_PYTHON 是解释器文件路径，不是带参数的命令字符串。
内层超时 120 秒、外层超时 150 秒；日志使用 UTF-8。
通过输出 JSON；失败返回 block 请求续轮。续轮后仍失败则显示失败原因并停止自动循环，
这代表门禁仍红，不代表验收通过。

首次使用需客户端信任项目及当前 hook 定义。CLI 使用 `/hooks` 审阅、信任；
桌面客户端按其提供的 hook 提示操作，没有入口时使用支持 hooks 的 CLI。
迁移文件已落盘不等于运行时已启用，不把脚本模拟测试称为真实会话自动触发验证。
没有修改用户全局配置，也没有替用户写入信任记录。

## 技能适配说明

- 保留 28 个技能的原名称、脚本、参考文件、模板、许可证与已入库依赖。
- Codex Bash 脚本使用 LF 行尾，并通过项目 .gitattributes 保持跨平台可执行。
- Claude Skill 调用改为读取项目技能入口；询问用当前可用提问工具；
  子代理不可用时采用明确的串行降级，不创建新聊天代替子代理。
- 手动触发策略转为 allow_implicit_invocation: false，移除 Claude 专用入口字段。
- prompt-refine 默认面向当前助手，用户指定目标时以指定目标为准。
- 修正判断练习的服务器绝对路径、走查 profile 的旧服务绑定与缺失模板链接，
  brainstorming 使用本仓文档位置与 Git 约定。
- cangjie 私有书稿仍放仓外；兄弟 devmd 不存在时确认实际工作目录，不自动创建旧机器布局。
- codebase-design 在缺少子代理工具时明确串行降级。

### 已升级为用户级的技能（2026-09-27）

`archify`、`baoyu-url-to-markdown`、`find-skills` 已移到当前用户的 `.agents/skills/`，保留原名；本仓 `.agents/skills/` 与 `.claude/skills/` 不再保留这三项，项目技能现为 25 个。上文 28 个为初次迁移数量。另一台机器需另行安装用户技能，单独拉取仓库不会获得这些技能。原 Claude 资源备份位于本机用户 `.agents/skill-backups/DailyWorkbench-20260927/`，不属于项目或自动发现目录。此次未更改全局 hooks、信任或鉴权配置。
- git-guardrails-claude-code 保留旧名称，新增 Codex 分支与可选 Python 脚本；
  当前 hooks.json 只有 Stop，没有启用危险命令拦截。
- 上游历史说明与品牌例子中的 Claude 名称保留；无需修改为 Codex。

## 检查与维护独立副本

`.codex/migration.json` 记录迁移来源提交、每个源文件与目标文件的 SHA-256 及适配类别。
UTF-8 文本的 CRLF 统一按 LF 计算；二进制保持原始字节，避免换平台后仅行尾变化就误报。

```powershell
python scripts/check_codex_migration.py
python scripts/check_codex_migration.py --json
```

检查只读：发现 source_changed/source_added/source_missing 表示来源变化；
target_changed/target_added/target_missing 表示副本变化或资源缺失。
非零退出码表示需要审阅，不自动覆盖副本，也不自动更新基线。
手动策略、技能集合及基本入口元数据也会校验。

更新流程：先看差异 → 逐项合并与适配 → 验证技能与 hooks → 审阅最终内容 →
显式重建基线。不要整包覆盖已适配副本。已审阅后才运行：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/build_codex_manifest.ps1 -AcceptReviewedChanges
python scripts/check_codex_migration.py
```

生成器只重建哈希基线，不修改 Claude 原件和技能。未审阅直接重建会掩盖漂移，
因此已有基线时必须显式传 AcceptReviewedChanges。Linux/macOS 可使用 pwsh 执行同一生成器。

## 验证与已知基线

自动验证覆盖门禁通过/失败/超时/防循环、子目录与空格路径启动、
副本差异与缺失资源、手动策略和可选 Git 护栏的模拟输入。
统一检查仍以 check_all.py 为唯一清单；首次迁移没有改前端或业务接口。

迁移前已有缓存戳检查失败（index.html、sw.js）。验收时以当时工作区检查结果为准；
迁移配置本身不要求修改前端资产，验证期间其他操作产生的资产变化保留并单独说明。
Windows 的 npx 启动修正为解析 npx.cmd，避免工具已安装却被误判为不可执行。
真实新会话的技能发现与受信任 Stop 自动触发，需要客户端实际验证；
脚本测试通过不能替代该项验收。

## 开发兼容与页面运行是两条链路

项目指令、skills 和开发 Stop hook 可用于 Codex 开发；它们不代表页面能调用 Codex。
页面「带工具」「直接蒸馏」仍默认 Claude，普通 HTTP 模型聊天保持独立。
实施与验收记录见 [双兼容计划](../../.claude/plan/codex-runtime-compatibility.md)。

```powershell
python -m backend.server 8080
```

从 `http://127.0.0.1:8080/index.html` 打开完整服务，默认绑定 127.0.0.1。
`python -m http.server 8080` 仅静态预览，没有 /api；8899 是显式选择的另一端口，不是默认值。
本地 agentProvider 为 claude/codex，WB_AGENT_PROVIDER 优先；配置启动时加载，修改后重启。
Claude 保留 claudeCmd/agentModel/agentBudgetUsd；Codex 用 codexCmd/codexModel，留空模型=CLI 默认，不继承 sonnet。
Windows 含空格路径推荐命令数组 `["node.exe绝对路径", "CLI入口.js绝对路径"]`，不要依赖 shell 拼接。
不复制 auth.json/全局配置，不自动跨引擎回退或重复发送内容；配置例见仓根 workbench.local.json.example。

**2026-09-26 P0 未放行。** 本机 0.147.0 鉴权与最小 JSONL 调用成功，临时 MCP 验证只读 5 工具、无 kb_save；
但关闭代码执行宿主后网页调用失败，隔离目录仍暴露用户级 skills 和编辑工具入口。
模型凭已有知识回答网页不能算真实抓取通过。因此 agentProvider=codex 明确报 P0 未通过，不启动 CLI。
没有可绕过安全门的配置开关；后续需证明工具/技能隔离及指定网页正文能力后，才新增可用 Codex 启动分支。

当前基础改造包含独立 Claude adapter、Codex 事件转换准备、后端签发的短期会话、180 秒总时限、
UTF-8 双管道消费、Windows Job Object/Linux 进程组回收、页面取消和失败终态。
取消、流提前结束、CLI 非零退出不能显示完成；失败保留已展示正文，写库仍经用户确认。
后端重启、会话过期或引擎更换后开始新话题；不能通过页面续接任意本机 CLI 会话。
MCP 为可选隔离依赖，主后端无需安装，见 [MCP README](../../backend/mcp/README.md)。
真实双引擎页面问答/蒸馏/续接、受信任开发 Stop 自动触发与 macOS 运行尚未验证。

本机 Claude 2.1.233 不支持仓库原有 --restricted/--permission-prompts 参数；后端现在提前检查并明确报错，
不改用更弱权限重试。需要支持这些安全参数的版本才可进行 Claude 真机验收。
Windows 标准 npm 包装脚本会解析到相邻原生 exe 或 Node 入口，不使用 shell=True；自定义命令推荐原生 exe 数组。

## 跨机缺口与漏提交核查

### 核查口径与边界

检查日期：2026-09-26；本机 Git 基线：`41a523a`。以下结论覆盖当前工作区，而不只覆盖该提交。
依据为本机源码、Git 状态、解释器/命令可用性检查及前述 P0 探测记录；未取得原开发机器的状态。
“当前未提交”“环境未安装”“私有配置未重建”“安全隐藏”“尚未实现/验证”必须分开，不能统称漏提交。
本章整理不安装依赖、不写凭据、不开放写工具、不解除 Codex 安全门，也不自动提交或推送。

### 缺口、影响与恢复方式

| 项目及分类 | 源码依据与本机状态 | 影响、恢复步骤与验证状态 |
|---|---|---|
| `kb_save`：安全隐藏，非漏提交 | 已跟踪的 [MCP 源码](../../backend/mcp/server.py) 在 `if not _READONLY` 下注册；[后端](../../backend/server.py) 有 `/api/kb/save` | 页面 Agent 的只读 MCP 不应看到它；继续由页面人工确认保存。不通过取消只读模式“修复”；真实页面保存尚未验收。 |
| 四个 KB 读工具：未发现源码缺失 | 同一 MCP 源码包含 `kb_tree/kb_note/kb_search/kb_deposits`；本机知识库与沉淀目录存在 | 临时 MCP 环境曾成功列出工具，当前后端环境下的实际调用仍待验收；先恢复解释器与路径配置。 |
| MCP Python 依赖：环境缺失 | [依赖声明](../../backend/mcp/requirements.txt) 已跟踪；当前后端解释器未安装 `mcp` | 选择固定 MCP 解释器并安装声明依赖，通过 `WB_MCP_PYTHON` 或 `mcpPython` 指定；不能依赖此前临时探测环境。主后端基本功能不需要它。 |
| 指定网页正文读取：能力未验证 | [Codex adapter](../../backend/clients/agent_codex.py) 的未放行理由与前述 P0 记录 | `WebFetch` 是 Claude 能力，不是缺失的 MCP 文件；Codex 必须实测读取指定 URL 正文，已有知识回答或网页搜索不算通过。 |
| `x_search`：可选环境/凭据缺失 | MCP 实现存在；[grok client](../../backend/clients/grok.py) 与 [配置解析](../../backend/core/config.py) 存在；无可解析 Bun/grok、无有效 xAI key | X 搜索不可用；如需启用，由用户安装依赖并在本地配置凭据，随后单独验收；不把 key 写入仓库或报告。 |
| OpenCLI：可选取数依赖缺失 | 配置解析支持命令，当前无可解析 OpenCLI | 相关取数源跳过；需要这些来源时按现有启动说明配置命令并验收，不影响基础工作台。 |
| Claude CLI：安全能力不匹配 | 本机 2.1.233；[Claude adapter](../../backend/clients/agent_claude.py) 要求 `--restricted/--permission-prompts`，本机不支持 | 页面 Claude Agent 提前报错；换用实际支持所需参数的 CLI 后复验，不指定未经验证的“可用版本”，不降权重试。 |
| Codex 页面启动/续接：未完成实现 | Codex adapter 只有事件转换准备；[公共入口](../../backend/clients/agent.py) 保持阻断，无可用执行分支 | 属于本轮未完成工作，不归咎于原机漏文件；P0 通过后再实现启动和受控续接，真实调用未验收。 |
| Codex 工具/skills 隔离：安全阻断 | 前述 P0 未证明隔离成立；模型报告的工具入口也不是独立能力证明 | 页面引擎保持关闭。必须证明无 shell、编辑、开发 hook/写 skills、额外 MCP，不能放宽权限强行接通。 |
| 项目开发 MCP 注册：可选配置未提供 | 本机无 `.codex/config.toml`；MCP 源码和 README 已有 | 若需要开发会话使用 MCP，单独审阅并配置项目级接入；不是基础启动必需文件，也没有证据说明曾存在而漏提交。 |
| 本地配置：需换机重建 | 本机无 `workbench.local.json`；KB 通过旧本地配置生效；[公共模板](../../workbench.local.json.example) 存在 | 从模板重建目标机器路径/命令；旧机器配置只能由用户安全迁移必要字段。私有配置、鉴权文件本来就不应提交。 |
| enrich/embedding/Zilliz：可选功能未配置 | 配置解析与相关业务源码存在，当前无有效连接配置 | 功能未启用，不据此推断文件丢失；确需使用时单独配置并验收，不阻塞核心工作台。 |
| 页面实测/Stop 触发：验证缺口 | 自动检查与真实 CLI/页面/受信任 hook 是不同验收层 | 双引擎问答、链接蒸馏、续接、取消回收、人工保存、开发 Stop 自动触发仍待实测；不得用模拟测试代替。 |

### 本轮待交付清单，不等于历史漏提交

以下是检查时的工作区交付范围。目录项表示完整资源集，不能只挑 `SKILL.md` 或入口脚本。
尚未提交的新文件与已跟踪文件的修改，另一台机器仅拉取现有 Git 提交都得不到。

| 状态/分组 | 文件或目录 |
|---|---|
| 未跟踪：项目配置与技能 | `AGENTS.md`、`.agents/`、`.codex/`、`.gitattributes` |
| 未跟踪：Agent 模块 | `backend/clients/agent_claude.py`、`agent_codex.py`、`agent_job.py`、`agent_process.py`（均在同目录） |
| 未跟踪：测试与维护 | `test_agent_runtime.py`、`test_codex_migration.py`、`scripts/test_agent_stream.mjs`、`scripts/check_codex_migration.py`、`scripts/build_codex_manifest.ps1` |
| 未跟踪：指南与计划 | `docs/guides/Codex项目迁移-指南.md`、`.claude/plan/codex-runtime-compatibility.md` |
| 已跟踪修改：后端与运行配置 | `backend/clients/agent.py`、`backend/core/config.py`、`backend/server.py`、`workbench.local.json.example`、`scripts/workbench.service` |
| 已跟踪修改：前端 | `js/core/agent-stream.js`、`js/views/ai.js`、`js/views/distill.js`、`index.html`、`sw.js` |
| 已跟踪修改：门禁与仓库约定 | `.gitignore`、`check_all.py`、`check_docs.py`、`README.md` |
| 已跟踪修改：文档与记录 | `backend/mcp/README.md`、`docs/README.md`、`docs/adr/0009-page-driven-agent.md`、`docs/requirements/需求台账.md`、`docs/requirements/需求演进史.md`、`.claude/plan/作战板-2026-09.md` |
| 单独审阅：现存产物 | `graphify-out/`，不默认纳入迁移交付 |

关键风险：已跟踪的 `agent.py` 导入上述四个新模块；仅提交已跟踪文件会导致换机导入失败。
`.agents/` 应包括脚本、参考、模板、许可证和必要资源；`.codex/` 应交付共享 hooks 与迁移清单，排除缓存与私有文件。
前端缓存戳和其他现存改动有混合来源，特别是 `index.html/sw.js`，应逐项审阅，不能认为整个差异都属于本轮。
保留已有 stash 与未跟踪产物，不自动恢复、删除或执行全量暂存。准备提交时重新生成路径清单，避免本表快照过期。

### 原机器核对：历史漏提交仍待证据

在原机仓库执行以下只读命令，分享路径、状态与提交标识即可；不收私有配置正文、密钥或鉴权文件：

```powershell
git status --short --untracked-files=all
git ls-files --others --exclude-standard
git log -5 --oneline
git diff --name-status
git rev-parse HEAD
git branch --show-current
```

对比两端分支和提交后再分类：原机未跟踪/工作区修改可能是漏提交；原机已有提交但目标端没有，需再核对是否未推送或分支不同。
仅凭本机缺文件无法确认这些历史原因。被忽略的本地配置属于环境重建；不要为了核查把凭据强制加入 Git。
若核查发现额外必要资源，补充路径与来源后再决定交付；不得凭空重建原机记忆或复制全局配置。

### 换机恢复与验收顺序

1. **交付文件**：确认分支/提交与上述文件集完整；运行迁移只读检查，先处理缺资源/源漂移/目标漂移，再考虑更新基线。
2. **Python/CLI**：基础后端先用固定 Python 启动；如需 Agent，再安装 MCP 到选定解释器，检查 Claude/Codex 命令与安全参数、用户本人登录状态。
3. **本地配置**：按公共模板重建 KB 路径、MCP 解释器和可选服务；核验目录存在，不输出 key，不复制全局鉴权文件。
4. **MCP 工具**：以 `--read-only` 实际列出五个工具（四个 KB 读工具加 `x_search`），确认无 `kb_save`；逐项验证所需工具，X 凭据缺失应明确报不可用。
5. **页面与 hook**：完整后端验证普通聊天/人工保存等核心功能；满足安全前提后再验 Agent。开发 hooks 由用户审阅并信任，不修改全局信任；无法实测标记未验证。

以下是供换机执行的示例，不表示本次已安装依赖或完成运行验收：

```powershell
# 仅在需要 MCP 时，对选定解释器执行；随后配置 WB_MCP_PYTHON 或 mcpPython。
python -X utf8 -m pip install -r backend/mcp/requirements.txt
Get-Command python,claude,codex,node,bun,grok,opencli -ErrorAction SilentlyContinue
claude --help | Select-String -Pattern 'restricted|permission-prompts'

$env:PYTHONUTF8='1'
$env:PYTHONIOENCODING='utf-8'
python scripts/check_codex_migration.py
python check_docs.py --check
python check_all.py --check --strict
```

统一检查清单仍以 `check_all.py` 为唯一入口；通过自动门禁不代表 P0、联网能力、页面或 hooks 已实测通过。
无可选 CLI/MCP/联网时仍应能使用核心工作台。Codex 页面未放行时保留普通聊天与复制指令退路，不自动跨引擎回退。

## 变更记录

| 日期 | 变更 | 原因 |
|---|---|---|
| 2026-09-26 | 补充跨机缺口分类、完整待交付清单、原机核对与恢复验收顺序 | 区分安全隐藏、环境缺失、当前未提交与未证实的历史漏提交，避免换机时遗漏新模块和资源 |
