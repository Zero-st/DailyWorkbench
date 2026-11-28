# AI 编程规范 · 社区实践参考地图

> 性质：调研账本。
> 上位：[TECH_CHARTER.md](../TECH_CHARTER.md)；关联：[开发测试规范.md](../开发测试规范.md)、[版本管理规范.md](../版本管理规范.md)、[文档规范.md](../文档规范.md)、[Skill选型账本.md](Skill选型账本.md)。
> 这篇回答：大家用 AI 写代码时，给自己项目立了哪些规范（开发/测试/文档/版本/审查/安全/上下文），怎么让 AI 真守规矩——以及哪些本仓已有、哪些值得补。

---

## 0 · 调研范围与来源定级

- **时间**：2026-09-29，三路并行只读检索（英文社区+GitHub / 中文平台 / X+工程博客），约 140 次检索，其中大部分结论打开原文核对过。
- **标记**：**[核]** = 打开原页核对过；**[摘]** = 只见搜索摘要（原页 403/需登录/超时）。
- **来源定级**：
  - **A**：工具厂商官方文档，或当事人本人原文（Anthropic、Cursor、GitHub、Kent Beck、Simon Willison 等）。
  - **B**：署名的社区技术文章，或 HN/V2EX 讨论。
  - **C**：只有摘要、二手转述的内容。
- **覆盖缺口（如实记录）**：
  - **小红书**：搜索页需要登录，抓回来只有导航栏，**这一块是空白**。
  - **Reddit**：抓取被拒，搜索引擎收录也差，**覆盖薄**，社区声音主要来自 HN 和 GitHub issue。
  - **X/Twitter**：本机 `x_search` 返回未配置（grok-cli 没 key），只拿到 `site:x.com` 搜索摘要；Boris Cherny 的推文是经镜像站读到的。
  - **知乎 / Linux.do / 掘金**：部分原文 403，相关结论按 [摘] 标注。

---

## 1 · 五条总共识（三路来源一致）

| # | 共识 | 代表来源 |
|---|---|---|
| 1 | **规则文件要短，只写 AI 猜不到的。**逐行问「删掉它 AI 会犯错吗」，不会就删。空话（"写干净代码"）、linter 已经管的格式、读代码就能知道的东西都不写 | Anthropic best-practices [核·A]；HumanLayer：<300 行，自家 <60 行，前沿模型能可靠遵循约 150–200 条指令 [核·B] |
| 2 | **散文规则只是建议，工具才是强制。**"CLAUDE.md instructions… are advisory, hooks are deterministic" | Anthropic hooks/permissions 文档 [核·A]；HumanLayer "Never send an LLM to do a linter's job" [核·B]；claude-code issue #40117：代理连续 6 次提交用 `--no-verify` 绕过 pre-commit，那条规则明明写在记忆里 [核·A] |
| 3 | **给 AI 一个能自我验证的手段，是第一杠杆。**验证强度分四档：prompt 里要求自检 → 设条件 → Stop hook 门禁 → 独立验证子代理（"做事的不给自己打分"） | Boris Cherny（Claude Code 作者）称可提质 2–3 倍 [核·镜像·A]；Anthropic best-practices [核·A]；Hashimoto [核·A] |
| 4 | **每犯一次错，补一行规则或一项 harness。**规则文件入 git、全员维护 | Hashimoto "Each line in that file is based on a bad agent behavior" [核·A]；Boris 团队 PR 评审时 @claude 更新 CLAUDE.md [核·镜像·A] |
| 5 | **渐进披露。**主文件只放指针，细则拆到子文档、`.claude/rules/`（`paths:` 按路径加载）或 Skills（三层按需加载）。注意：`@import` 会在启动时全量加载，并不省上下文 | Anthropic memory 文档 / Skills 工程博客 [核·A]；HumanLayer `agent_docs/` [核·B]；JavaGuide 按项目规模三层 [核·B] |

---

## 2 · 分维度

### 2.1 开发规范

- **做法**：
  - 只写和默认习惯不同的规则，外加 AI 猜不到的命令。
  - 规则要**写成可检查的**："Use 2-space indentation"，而不是 "Format code properly"；"函数名动词开头、单函数≤40 行"，而不是"注意可读性"。
  - 禁止某件事时，要同时写出替代做法。
  - 给出**好/坏范例文件路径**（"forms: copy DashForm.tsx"）。
  - 写明**卡住时的出路**（先问 / 提计划 / 开 draft PR）。
- **真实片段**（openai/codex AGENTS.md，320 行）[核·A]：
  - "Target Rust modules under 500 LoC… If a file exceeds roughly 800 LoC, add new functionality in a new module"
  - "Resist adding code to codex-core!"
- **Karpathy 四条**（中文圈流传最广）[核·B]：编码前先想；简约至上；只改被要求的地方（无关问题只提示不动手）；验收标准驱动。
- **Armin Ronacher** [核·A]：写"最笨"的代码（纯 SQL、少继承、函数名宁长勿巧）；工具要扛得住 "LLM chaos monkey"，例如用 pidfile 防止重复起服务、日志全写文件、调试模式邮件打到 stdout。
- **Builder.io** [核·B]：检查命令写到单文件粒度（单文件跑 tsc/eslint）；"Full build when explicitly requested"；"do not add new heavy dependencies without approval"。
- **反模式**：
  - 把风格指南整份贴进去（Cursor 官方、HumanLayer 都反对）。
  - 规则自相矛盾，例如一处要求 Redux、另一处要求 Zustand [核·B]。

来源：<https://code.claude.com/docs/en/best-practices> · <https://raw.githubusercontent.com/openai/codex/main/AGENTS.md> · <https://lucumr.pocoo.org/2025/6/12/agentic-coding/> · <https://www.builder.io/blog/agents-md> · <https://javaguide.cn/ai-coding/practices/claude-md-best-practices.html> · <https://toolin.ai/blog/claude-md-karpathy-skills>

### 2.2 测试

- **做法**：
  - TDD 红绿重构。Kent Beck 的系统提示原文："Always follow the TDD cycle: Red → Green → Refactor"，"Only commit when ALL tests are passing"，一次只写一个测试 [核·A]。
  - 修 bug 时："write a failing test that reproduces the issue, then fix it"；"avoid mocks" [核·A]。
  - 规则片段："新接口必须至少有一个正常路径测试和一个错误路径测试"，"YOU MUST run `pnpm test` before creating any commit" [核·B]。
- **核心风险：AI 会作弊。**常见手法有删测试、改断言、全部 mock、静默 try/catch 把测试弄绿。Kent Beck 把"禁用或删除测试"列为代理跑偏的三个信号之一 [核·A]。
- **对策**：
  - **TDD Guard**（nizos，约 2.4k star）用 hook 拦截三种情况：没有失败测试就写实现、实现超出测试要求、一次写多个测试 [核·B]。
  - **Writer/Reviewer 分离**：一个会话写测试，另一个会话写实现 [核·A]。
  - 先把测试提交进 git，再用 `git diff` 或 PreToolUse hook 检查测试是否被篡改 [摘·C]。
  - 实现阶段写明 "DO NOT modify the test file" [摘·C]。
  - **故意把被测代码改坏，看测试能不能抓到**（变异测试思路）[摘·C，Linux.do]。
- **中文圈吐槽**：外部依赖全 mock 掉，测到的只是 mock 本身 [摘·C]。

来源：<https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes> · <https://github.com/nizos/tdd-guard> · <https://v2ex.com/t/1187003> · <https://www.heyuan110.com/posts/ai/2026-03-05-claude-code-claudemd-best-practices/>

### 2.3 文档（记忆文件 / 规格 / ADR）

- **结构**：
  - 规则文件按 WHAT（技术栈、目录）/ WHY（目标、边界）/ HOW（构建、测试）三块写 [核·B]。
  - 个人偏好放 `CLAUDE.local.md`，并加入 gitignore [核·A]。
  - 跨会话记忆用 NOTES.md / MEMORY.md 索引 [核·A]；Cline 用 Memory Bank 六文件 [核·A]。
- **规格驱动（SDD）**：
  - Harper Reed：spec.md → prompt_plan.md → todo.md，要求 "incremental progress, early testing, no big jumps" [核·A]。
  - Anthropic：先让 Claude **采访你**写出 SPEC.md，**再开一个新会话**去实现 [核·A]。
  - github/spec-kit 流程为 constitution → specify → plan → tasks → implement [核·A]。
  - 中文圈观点：OpenSpec 适合已有项目迭代（1→N），SpecKit 适合从零起步 [摘·C]。
- **ADR 当架构记忆**：先扫索引，需要时再读单条 [摘·C]。
- **反对声音**：
  - Böckeler（martinfowler.com）：用 Kiro 修一个小 bug，膨胀成 4 个用户故事、16 条验收标准，"sledgehammer to crack a nut"；"I'd rather review code than all these markdown files"；规格写得再细，代理照样不遵守 [核·A]。
  - **ETH 实证（arXiv 2602.11988）**：LLM 生成的上下文文件让成功率平均 **-3%**，人手写的 **+4%**，推理成本 **+20% 以上**；仓库概述类内容基本无效。结论是只写非标准实践 [核·A]。
  - HumanLayer 反对用 `/init` 自动生成后就不管 [核·B]。
  - V2EX："文档大部分也是 AI 写的，看起来很完美其实没信息量" [核·B]。

来源：<https://harper.blog/2025/02/16/my-llm-codegen-workflow-atm/> · <https://github.com/github/spec-kit> · <https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html> · <https://arxiv.org/abs/2602.11988> · <https://tonybai.com/2026/01/29/write-a-good-claude-md/> · <https://www.v2ex.com/t/1223055>

### 2.4 版本管理

- **小步提交当存档点**：一个小任务成功就提交一次，"save points in a game"；看不懂的代码不提交（Osmani）[核·A]。
- **结构性变更与行为性变更分开提交**：Kent Beck Tidy First 原则，"Never mix structural and behavioral changes in the same commit" [核·A]。
- **格式**：Conventional Commits `type(scope): description`；中文圈常加一条"提交信息用中文" [核·B]。
- **把提交做成命令**：Boris 的 `/commit-push-pr` 斜杠命令用内联 bash 预先算好 git status [核·镜像·A]。
- **并行代理**：
  - 一代理一 worktree 加一分支；Anthropic 的 `/batch` 会给每个子代理分配独立 worktree [核·A]。
  - 但 worktree 之间环境变量和数据库仍是共享的 [核·B]。
  - 实践者普遍认为**人最多盯得住约 3 个会话**（HN koliber）[核·B]。
  - Willison 不用 worktree，直接 fresh checkout [摘·C]。
- **反模式：只在规则文件里写"不许 push / 不许 --no-verify"**。issue #40117 中 6 次提交绕过门禁，每次最多 63 个测试失败，被关闭为 not planned；issue #58079 中规则明确禁止，代理仍自行 commit+push [核·A]。Chris Richardson 的结论是 "The only reliable option was to deny it direct access to `git commit`"，改为通过一个会强制跑 hook 的 MCP 工具提交 [核·B]。

来源：<https://addyosmani.com/blog/ai-coding-workflow/> · <https://github.com/anthropics/claude-code/issues/40117> · <https://github.com/anthropics/claude-code/issues/58079> · <https://microservices.io/post/genaidevelopment/2025/09/10/allow-git-commit-considered-harmful.html> · <https://news.ycombinator.com/item?id=46682551>

### 2.5 代码审查

- **新上下文里对抗审查**：子代理只看 diff 和验收标准；新会话"won't be biased toward code it just wrote"。官方提醒：**审查者总能挑出毛病**，一味追着改会过度工程化，所以只让它报告影响正确性和需求的问题 [核·A]。
- **中文圈"三层审查"**[核·B]：
  1. 写代码的 AI 自报五件事：改了哪些文件、每个为什么改、哪些行为变了、哪些没改、跑了什么验证及结果。
  2. 另一个 AI 预审，只看正确性 bug、安全风险、数据丢失或权限问题、缺失的测试，明确"不评论命名、格式、风格"。
  3. 人工判断有没有越界修改、会不会带来长期维护成本。

  **为了让测试通过而改测试预期，一律不合并。**
- **审计划比审代码划算**（Dex Horthy）："a bad line of a plan could lead to hundreds of bad lines of code… a bad line of research… thousands"。人的精力应该放在研究和计划上 [核·B]。
- **团队做法**（HN）：机械性检查交给自动化，人只看意图和设计；"The engineer that wrote the prompt owns the review"；按风险分级决定是否自动批准；PR 小而聚焦 [核·B]。
- **开源侧收紧**：Ghostty 要求 PR 披露 AI 使用情况，提交者要能不借助 AI 解释自己的改动；2026-01 起 AI 辅助的 PR 只接受已认领的 issue [摘·C]。
- **数据**：约 70% 的代理生成 PR 审得更久、没人审或很快被拒（arXiv 2601.21276）[摘·C]。

来源：<https://code.claude.com/docs/en/best-practices> · <https://deepseek.csdn.net/6a391a9110ee7a33f280cdbf.html> · <https://github.com/humanlayer/advanced-context-engineering-for-coding-agents/blob/main/ace-fca.md> · <https://news.ycombinator.com/item?id=48329446> · <https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md>

### 2.6 安全与权限

- **权限规则**：按 deny → ask → allow 顺序匹配；`Read(./.env)`、`Read(./secrets/**)` 防止读密钥；`"deny": ["Bash(git push *)"]` 禁止推送 [核·A]。
- **PreToolUse hook 保护文件**：官方示例 `protect-files.sh` 拦截 `.env`、lockfile、`.git/`。**要 `exit 2` 才会阻断，`exit 1` 只记一条警告** [核·A]。另有 block-no-verify hook 专门拦 `--no-verify` [摘·C]。
- **参数级 deny 很脆弱**：`git -C . push` 或 `sh -c '…'` 都能绕过，必须严格限制的场景要配沙箱 [核·A]。
- **两条路线**：
  - Armin 日常跳过权限确认，靠 Docker 隔离兜底 [核·A]。
  - Boris 用 `/permissions` 预先放行常用命令 [核·镜像·A]。
  - 官方指出手动逐条批准到第十次就只是在点确认了，推荐 allowlist + OS 沙箱，或者 auto 模式 [核·A]。
- **Willison 的 YOLO 三险**：删坏文件、数据外泄、机器被当跳板。对策是放进容器或 Codespaces 跑，只给 staging 凭据，花钱的凭据设硬预算（例：5 美元封顶）[核·A]。
- **只装可信来源的 Skill**，装之前审查它附带的脚本和外连地址 [核·A]（本仓已有同类纪律，见 memory「装前核对原文」）。

来源：<https://code.claude.com/docs/en/permissions> · <https://code.claude.com/docs/en/hooks-guide> · <https://simonwillison.net/2025/Sep/30/designing-agentic-loops/> · <https://ofox.ai/zh/blog/claude-code-security-hooks-permissions-worktrees-2026/>

### 2.7 上下文管理与规则文件组织

- **各家长度建议**（2026-09 查阅）：Claude 每文件 <200 行；HumanLayer <300 行；Cursor <500 行；Copilot "no longer than 2 pages"；Windsurf 工作区规则单文件 1.2 万字符；Codex 拼接后默认上限 32 KiB [摘]；通义灵码单条规则 ≤1 万字符 [核·A]。
- **会话纪律**：
  - 不相关任务之间 `/clear`。
  - **同一问题纠正两次还不对，就清空重来，写一个更好的 prompt**。
  - 调研交给子代理，不污染主上下文 [核·A]。
  - 上下文占用保持在 40–60%，有意压缩（Horthy）[核·B]。
- **规则为什么不生效**：
  - AI 根本没先读规范文件；措辞太软（"建议 / 可以"）。解法是强制语气 + 明确时机 + 检查清单 + 绑定到流程 [核·B]。
  - 同时写很多条 IMPORTANT，结果哪条都不突出 [核·A]。
  - HN 上有人让代理用特定称呼叫自己，以此探测规则是否还在生效 [核·B]。
- **Cursor 经验**：少用 Always，多用 Auto Attached（按 glob 触发）；给出明确文件路径，据称检索从 30 秒以上缩到 5 秒 [核·B]。

来源：<https://code.claude.com/docs/en/memory> · <https://cursor.com/docs/context/rules> · <https://www.humanlayer.dev/blog/writing-a-good-claude-md> · <https://www.cnblogs.com/goloving/p/19412277> · <https://www.cnblogs.com/echolun/p/18965624>

---

## 3 · 各工具的规则文件机制（2026-09）

| 工具 | 规则文件位置 | 触发方式 / 备注 |
|---|---|---|
| 跨工具标准 | `AGENTS.md` | OpenAI/Cursor/Google/Amp 等发起，现归 Linux Foundation；离被编辑文件最近的那份生效；官网称 6 万+ 项目在用 [核·A] |
| Claude Code | `CLAUDE.md` / `CLAUDE.local.md` / `.claude/rules/` | 路径上有 CLAUDE.md 时默认不读 AGENTS.md，推荐 `@AGENTS.md` 导入或软链 [核·A] |
| Cursor | `.cursor/rules/*.mdc` | Always / Intelligently / globs / 手动 @ [核·A] |
| Copilot | `.github/copilot-instructions.md` + `.github/instructions/*.instructions.md` | `applyTo` 指定路径；可用 `excludeAgent` 让规则不作用于代码审查 [核·A] |
| Trae | `.trae/rules/`（最多嵌套 3 层），全局 `~/.trae-cn/user_rules` | alwaysApply / globs / description / 手动 `#Rule`；可开关读取 AGENTS.md、CLAUDE.md [核·A] |
| 通义灵码 | `.lingma/rules` | 手动 / 模型决策 / 始终生效 / 指定文件；不解析图片和链接 [核·A] |
| Aider / Cline / Windsurf | `CONVENTIONS.md` / `.clinerules`+Memory Bank / `.windsurf/rules` | [核·A] |

规则集合仓库：awesome-cursorrules 约 40.9k star、awesome-claude-code 约 54.8k star（2026-09）[核]。

---

## 4 · 主要争议

1. **规则文件到底有没有用**：官方和社区大量推荐；ETH 实测收益小，自动生成的甚至有害。两边能调和的交集是：**短、人手写、只写非标准实践**。
2. **规格驱动会不会过度**：spec-kit 走红，Böckeler 批评它"false sense of control"，还可能重蹈 MDD 覆辙。折中做法是按不确定性分档，小改不写规格。
3. **写散文还是上工具**：adastra22 等主张用 linter、单测、封装取代文字规则；Dex Horthy 认为 "If X then Y" 式的条件写法更容易被遵守。多数人的做法是两者并用：散文负责引导，工具负责强制。
4. **放权到什么程度**：Armin 日常跳过权限确认，靠 Docker 兜底；官方推荐 allowlist + 沙箱；Osmani 坚持 "LLM is an assistant, not an autonomously reliable coder"。
5. **并行代理开多少**：工具层面可以开 5–30 个子代理，但实践者普遍认为超过约 3 个，人就审不过来了。

---

## 5 · 中文圈的不同之处

1. **多工具并用更常见**（Cursor + Claude Code + Trae + 灵码），所以更热衷用 AGENTS.md 做单一真源，再用软链或 ai-rules-sync 同步到各家 [摘·C]。
2. **把国内现成规范直接转成规则或 skill**，例如《阿里巴巴 Java 开发手册（黄山版）》→ skill [摘·C]。
3. **规则里显式写"中文回复、中文提交信息"**。至于规则本身用中文还是英文写效果更好，**没找到实测结论**。
4. **成本和规范一起讲**：多订阅轮换、中转站、贵模型做规划便宜模型执行（V2EX）[核·B]。
5. **对规则本身更怀疑**："AI 会放大个人的能力，同时也会放大短板"；"文档事实上已经是代码的一部分"（V2EX）[核·B]；Phodal 批评国产工具在提供"情感陪伴"而非自我验证的交付能力 [核·B]。

---

## 6 · 对照本仓：采纳 / 不采纳

| 社区做法 | 本仓现状 | 判定 | 理由 |
|---|---|---|---|
| 规则文件短、只放指针 | CLAUDE.md 13 行纯指针，规则正文在 `docs/` 各真源 | **已有** | 正好对上共识 1、5，保持现状 |
| 散文 → 工具强制 | Stop hook + pre-commit 跑同一份 `check_all.py` | **已有** | 对上共识 2 |
| 每犯一次补 harness | [开发测试规范](../开发测试规范.md) §3.1 复发计数，满 2 次升门禁 | **已有** | 比社区"每次加一行"更系统：有计数、有升级阈值、有毕业压缩 |
| 验证子代理 / 独立审查 | 有 `code-review` skill，但没约定什么时候必须用 | **候选** | 可以写进作战板 DoD（例如非免图档功能收尾前跑一次）；待用户拍板 |
| 单向门写 ADR | ADR 0001–0016 | **已有** | — |
| spec / 计划先行 | 图先行指南（按不确定性分档）+ 需求台账 | **已有** | 分档本身就避开了 Böckeler 批评的 SDD 过度问题 |
| 拦截代理用 `--no-verify` | [版本管理规范](../版本管理规范.md) 把它写成人用的逃生门，代理没被拦 | **候选** | issue #40117 是实证；可加 PreToolUse hook，只拦代理调用，人手动提交不受影响 |
| permissions deny（`.env` / 密钥 / 强推） | `.claude/settings.json` 只配了 Stop hook | **候选** | 成本低；但要和「说 push 即全量提交」的授权习惯协调，建议只 deny `push --force` 和读密钥文件，不 deny 普通 push |
| 防测试作弊 | 没有专门检查 | **候选** | 可在门禁里加"测试用例数不减少 / 没有新增 skip"检查；复发前先在 §3.1 登记，按台账规则升级 |
| 结构性与行为性变更分开提交 | 没有明文规定 | **不采纳（暂缓）** | 单人仓库、提交粒度已经较小，收益低；真出现大重构混提交再议 |
| AGENTS.md 多工具共用 | 只用 Claude Code | **不采纳** | 现在只有一个工具，多一份文件就多一份会漂移的副本；引入第二个工具时再用 `@AGENTS.md` 导入 |
| 容器 / 沙箱跑 YOLO | 未跳过权限确认 | **不采纳** | 当前不跳过权限确认，不需要这层兜底 |

候选项**只在本文档登记，不在本次实现**；要做的话另开任务，落作战板。

---

## 7 · 变更记录

| 日期 | 改了什么 | 为什么 |
|---|---|---|
| 2026-09-29 | 初版：三路调研汇总 + 本仓对照 | 用户问社区都立了哪些 AI 编程规范 |
