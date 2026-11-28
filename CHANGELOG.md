# 更新日志 Changelog

本项目所有值得记录的改动都写在这里。

- 格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)；
- 版本号遵循 [语义化版本 SemVer](https://semver.org/lang/zh-CN/)；
- 提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/)。
- **本文件只记「做了什么」（简）**；「为什么这么做、代价与取舍」（详）见对应 `docs/` 设计文档与 `docs/adr/`；方向见 `docs/planning/知识飞轮-路线图.md`。规则见 [`docs/版本管理规范.md`](docs/版本管理规范.md)。

版本语义（本项目，无对外 API）：**MAJOR**=北极星/架构级变化或破坏用户数据·URL｜**MINOR**=新模块/新能力｜**PATCH**=修 bug/小优化。`0.x` 表示仍在演进、未冻结。

---

## [Unreleased]

### Changed · 2026-11-04
- 今日页采用批准的宽屏任务主栏与轻侧栏：待办已完成折叠、紧凑计时、复盘按需展开；移除更多工具，低频数据操作收至左下，原本地数据保留。按截图反馈提高正文、标题与按钮可读性，收紧空态留白、侧栏调为336px。刷新安排仅在今日显示，且只读每日计划。
- 公共Edge工具升级1.0.1，桌面新开与复用均确认实际最大化；两调用入口兼容1.0.0/1.0.1。只读检查不改窗口，窗口失败单独报告；控制通道与页面就绪另行核验。原任务B007/B008保存验证与限制。

### Changed · 2026-10-30
- Windows 打开入口统一使用8899后端与工作台专用Edge，复用独立公共工具1.0.0；真实服务启动、身份核对、浏览器进程与端点校验、重复复用及服务自动拉起通过。页面、缩放和旧数据迁移待UI复验，见原任务B005。
- 进度页改为“总览＋项目 Tab”：总览紧凑比较，项目内突出首项行动与完整阻塞，交付和来源折叠；仅 DailyWorkbench 显示原作战板明细。保留选中项目、折叠与阅读位置，支持键盘切换；复用既有只读接口与复制工具，不新增任务执行或数据契约。实施见原任务 B004。

### Removed · 2026-10-28
- 按 ADR 0018 退役收件箱、知识库、蒸馏库、模型管理及 AI 副驾、资讯 AI 讲解、捕获扩展、工作台 MCP、知识库自动备份；删除运行代码、初始化、专属样式与依赖，旧接口返回 404。
- 今日温故、写库按钮及旧内容指标退出当前界面；旧页面状态回到今日。保留历史数据、私有配置及独立资讯处理链路；缓存升级清除旧资产并保留最近成功的资讯数据。

### Changed · 2026-10-28
- 视频项目进度卡精简为目标、阶段、首项行动、完整阻塞、快照时间和来源；其余行动沿来源顺序折叠，保留建议/已确认区分，复用现有卡片与原生折叠。离线卡统一标注“缓存 · 待核对”；刷新仍为只读。实施与验证见 [.claude/plan/codex-project-progress.md](.claude/plan/codex-project-progress.md) B002。

### Added · 2026-10-15
- Codex 多项目进度试点：原记录保留，CLI 生成带来源哈希的快照；新增只读项目汇总和每日计划接口。
- 今日显示用户确认的主任务与最多两个备选，草案独立；原记录变化、跨日与离线缓存均显示提示。
- 新增 [共用收尾指南](docs/guides/Codex项目进度-指南.md) 与 ADR 0017；本机接入工作台、研究数据抓取。用户一周试用尚待完成。
- 新接口限定本机 Origin/Host；静态文件服务拒绝读取本机 JSON 配置和进度文件。 · 下个版本目标

> **2026-09-22 门禁清单收敛为唯一真源 + 前移到提交前**（缘起：用户问「每次提交前检查代码质量，总结坑点整理为规则文档，下次 commit 前先扫规则再审查，这方案怎么样」。查证：**该机制已存在且比提议版本更成熟**——§3.0 不但有「坑点怎么进来」，还有升级与删除两个出口。真缺口只有两个：①触发点无强制力，`.git/hooks` 为空、门禁只在 push 后的 CI 跑；②台账只进不出，膨胀后「扫一遍」必然退化成走过场。**新写一份规则文档恰是 §3.0 禁止的第 3 份副本**，故改为补强触发与封顶）：

### Added
- **`check_all.py` —— 门禁清单的唯一副本**。六项：缓存戳 / 设计令牌 / 文档 / flake8 / pytest / 类型契约，实测**全绿 2.7 秒**。三个触发点全部改调它：`.claude/hooks/gate.py`（Stop hook，每轮收尾）· `.githooks/pre-commit`（**新增**，每次提交前）· `.github/workflows/ci.yml`（push/PR）。红绿证据：塞一个 🚀 进 `index.html` → 退出码 **1** 且指名 `tokens` 门；还原 → **0**。
  - **下游一律带 `--check`**，因为实测有两个语义陷阱：`check_docs.py` 无参是报告模式**恒退 0**（不带就是假绿），`bump_version.py` 无参会**写盘**（在 hook 里误调会改工作区）。已写成测试锁死。
  - **`--skip=` 是显式排除**，打印 `EXCLUDED` 并计数，误拼直接红（实测 `--skip=tscc` → 退 1）。CI 的 python job 没有 Node，用 `--skip=tsc` 把类型契约交给独立 `types` job——**靠「工具不在就静默跳过」会让 `--strict` 形同虚设**，那就是宪章维度三禁的假绿。
  - **`--stats`**：读 `gate-hits.local.jsonl`（本机私有、已 gitignore），按命中次数排序，给 §3.0 反向判据当输入。**明确写死「零命中 ≠ 无用」**——可能正因有威慑力而无人触犯，故只排序、不自动删。
- **`.githooks/pre-commit`**：本地提交前机器门禁，一次性启用 `git config core.hooksPath .githooks`（换机需重做）。逃生门 `git commit --no-verify`，代价是 CI 仍会红。**刻意留逃生门**——没有逃生门的门禁最终会被整体拆掉。
- `check_all` 7 条测试（`test_workbench.py`，全部用替身门禁，**绝不真跑**，否则 `check_all` 内部调 pytest 会递归）。全量 **108 passed**。

### Changed
- **[`docs/开发测试规范.md`](docs/开发测试规范.md) §3.1 拆成两段，给人读区封顶**：**§3.1 在办**（📄 档，还靠人记，现 4 条，提交前扫这段就够）/ **§3.1b 已毕业**（🤖 门禁盯着，压成一行索引，现 4 条）。理由：清单一膨胀，「提交前扫一遍」必然退化成走过场——**即宪章禁的 `|| true` 假绿的人肉版**。条目升级即搬走。
- **§2 阶梯①「静态门」不再枚举脚本**，改指 `check_all.py`。
- **[`docs/版本管理规范.md`](docs/版本管理规范.md) §4 发布清单第 3 步改为指针**。该行原本列的是 `bump_version.py --check` + `pytest` + `tsc`，**漏了 `check_design_tokens.py` 与 `check_docs.py`**，与 CI 的五步已经漂成两份——正是 §3.1b「活文档漂移」那条坑。同时去掉第 2 步里硬编码的本机 anaconda 绝对路径（§3.1「硬编码环境绑定」），改用 `WB_PYTHON`。
- `CLAUDE.md` 第 6 条改为指向 `check_all.py` + 两个触发点。

### Fixed
- **门禁清单自身出现副本**（新坑，已记入 §3.1b 并当场结算）：`gate.py` 初版自带 4 项清单，与 `check_all.py` 的 6 项**建起来当天就漂**（少了 flake8 与 tsc）。已把 `gate.py` 的 `GATES` 收成一项——调 `check_all.py`。

> **2026-09-21 坑点复发治理**（缘起：用户问「豆腐块这个坑一直反复出现，是不是该记录下来别再犯」。查证：**已经记录了五遍，仍复发 3 次**）：

### Added
- **[`docs/开发测试规范.md`](docs/开发测试规范.md) §3 从「已知坑点清单」升为「已知坑点台账」**，新增 §3.0 **升级判据**——*同一个坑复发第 2 次 = 文档失效的实证，必须升级防护等级，**禁止再写第 3 份文档***。三档：文档 📄 → 门禁 🤖 → 设计 🏗（与心法 §4「绝不跳档」同一逻辑，对象从功能换成防护）；反向判据「拦不住真实事故的门禁该删」防通胀。首批登记 7 条，其中「状态字段说谎」「活文档漂移」两条标 🔴 已达升级线、**只登记不动手**（各需独立设计，塞进本批会变成「什么都做一点」的元工作）。
- **`check_design_tokens.py` 加 emoji 硬门**：扫 `index.html`，**必须为 0**（现实测 0）。红绿证据：塞一个 🚀 → `FAIL` 退出码 1；还原 → `OK` 退出码 0。**刻意不扫 `js/`**——`progress.js` 的 `SYM` 映射表与 `icons.js`/`util.js` 注释里的 emoji 是**解药不是病**，扫了会误报，误报会逼人加豁免、豁免最终让门禁失效。宁可门小而真（宪章维度三：禁「看着在测其实没测」）。

### Changed
- **[界面设计准则](docs/design/界面设计准则.md) §4 从「图标策略」扩为「图标与数据渲染」** v1.3：新增红线 5「**任何外部数据（markdown / JSON / 接口返回）进入页面前必须过一层渲染层**」——符号→文字标签 / 行内 markdown→HTML / 用户文本→转义。09-21 一次走查同时抓到「状态符号直出」与「markdown 语法直出」两个 bug，**根因是同一个**，而原 §4 只说「图标」，措辞覆盖不到「数据里带的符号」，于是规则在场也没拦住。标题挂上复发 4 次的履历与门禁指针。
- **§6.1 六步 → 七步**：新增可粘贴的豆腐块自检脚本（`evaluate_script` 统计 DOM 里的 emoji 残留，期望 0）。`js/` 那半门禁扫不干净，用「可粘贴的命令」补，而不是一句「记得检查」。
- **订正 [开发心法](docs/principles/开发心法-多维思维总纲.md) §1 的不实陈述**：原写 emoji 豆腐块「（走查 U1，已修）」——实际立规后又复发 3 次，非「已修」。

> **2026-09-21 门禁前移到会话内（Stop hook）**（缘起：用户追问「每次踩过的坑是不是也单独写个文档记录，AI 写代码前先扫描、加入上下文，就不会犯同样错误」。查证：**坑点台账早就存在**（§3.1），且这条路在本仓**有实测反证**——emoji 规则同时写进 5 个文档、每次会话自动注入，**仍复发 3 次**。缺的不是文档是**反馈时机**：门禁只在 CI 跑，agent 在会话里看不到结果）：

### Added
- **`.claude/hooks/gate.sh` + `gate.py` + `.claude/settings.json`**：Stop hook 收尾门禁。agent **每轮结束前**自动跑 `check_docs` + `check_design_tokens` + `bump_version` + `pytest`，红了**把失败原文喂回去、不让它结束**。实测单轮 **1.25 秒**，全绿静默无感。
  - **先做最小测试再做真门禁**（照 §2 纪律）：官方文档对 command 类型 hook 的 `reason` 去向没写死（`continueOnBlock` 只出现在 prompt hooks 章节），故先用**一次性自解除探针**实测——确认 `{"decision":"block","reason":...}` **确实进入 agent 上下文并阻止回合结束**，**不需要** `continueOnBlock`。实测结论而非文档推断。
  - **防循环**：`stop_hook_active` 为真即放行（官方字段名）；另有 Claude Code 兜底「连续 block 8 次强制放行」。
  - **解释器择优**：`$WB_PYTHON` → 仓内 `.venv/venv` → `python3` → `python`，且**优先选装了 pytest 的那个**——本机实测 `/usr/bin/python3` 没有 pytest、`python` 根本不在 PATH，选错会让测试门每轮假红。`gate.sh` **内无任何机器绝对路径**（§3.1「硬编码环境绑定」那条坑），本机路径放 `.claude/settings.local.json` 的 `env`。
  - **刻意不做豁免开关**：豁免会让门禁失效（同 `check_design_tokens.py` 的判断）。要停就显式删 `settings.json` 那段。解释器缺 pytest 时**如实报红**，不静默跳过（禁假绿）。
- **[开发测试规范](docs/开发测试规范.md) §3.3「会话内门禁」**：记录上述做法、实测依据，以及**它拦不住的四件事**（只护 agent 会话／只拦机器可判定的坑／是 🤖 档不是 🏗 档／半年没拦下真实事故就该删）。
- `.gitignore` 补 `.claude/settings.local.json`——此前只靠用户**全局** `~/.config/git/ignore` 忽略，别人 clone 后没那条规则，机器路径会被提交。

### Changed
- **§3.0 三档表的「门禁 🤖」档拆成两处**：① **会话内**（Stop hook，反馈快、agent 当场自己修）② **CI**（push 后最终防线）。新坑**优先挂会话内**，CI 兜底不可省——hook 只护 Claude 会话，手工改代码绕得过。
- `CLAUDE.md` 加第 7 条「**踩坑先登记**」（台账是**复发计数器**不是备忘录，到 2 次当场升门禁，**别再写一份坑点文档**）；第 6 条门禁补 Stop hook 说明。原第 7/8 条顺延为 8/9。

> **2026-09-21 文档规则收敛 + `check_docs.py`**（缘起：用户说「我感觉我的项目文档有点乱，是否可以编写个文档生成以及规范命名的说明规则文档」。查证：**规范早就写全了**（`docs/README.md` §1–§4），乱的是它有 **3 份会漂移的副本且已打架**，且零机器校验——正是上面 §3.0 台账里「活文档漂移 🔴 已达升级线」那条。照「禁止再写第 3 份文档」，不新增第 4 份，改为**收敛成 1 份 + 上门禁**）：

### Added
- **[`docs/文档规范.md`](docs/文档规范.md)**：规则**唯一真源**。规则正文从 `docs/README.md` §0–§3 **迁入（搬家，非复制）**，`docs/README.md` 退为纯索引。新增两节现有规范本就缺的内容：**§4 文档生成流程**（§4.0「这篇该不该存在」三问 → §4.1 五步 → §4.2 各品类骨架 → §4.3 写作红线 → §4.4 退役）与 **§5 真源表**（谁放规则、谁只许放指针）。
- **`check_docs.py`**：四项硬门 —— **C1** 索引一致性（每篇 .md 都有索引行、链接都能解析）· **C2** 命名词表符合 · **C3** 副本冲突（`doc-filing/SKILL.md` 与仓根 `README.md` 长回规则正文即红）· **C4** 索引行 ≤200 字符。接进 `ci.yml`（排在 `check_design_tokens` 之后）。
  - **词表不在脚本里留第二份副本**：从 `docs/文档规范.md` §2 的哨兵表格解析，改表即改门禁。**解析失败 fail closed**（哨兵丢失 / 位置列 typo / 规则数异常少 → 直接红），绝不「空规则集 → 全绿」；4 条 pytest 专盯这个失败模式，因为它在真仓库上永远表现为「通过」。
  - 红绿证据（7 项对抗测试全部按预期变红、基线绿）：词表副本单行写回 → C3 行级；拆成每行一个词绕过 → C3 文件级；`design/随手记.md` → C1+C2；删索引行 → C1 漏收；删文件留索引 → C1 死链；220 字符索引行 → C4；哨兵丢失 / 位置列写成「末尾」→ fail closed。
  - **C3 的信号是「词与目录名同行共现」，不是全文词频**。首版按全文词数（阈值 6）在仓根 `README.md` 上误报——6 个词散落在产品功能表、`data.json` 的「账本」比喻、CI 表格里，无一构成映射。照 §3.0 反向判据改准信号而非调阈值，误报 1 → 0。

### Changed
- **规则的 3 份副本削成「1 真源 + N 指针」**：`doc-filing/SKILL.md` 删掉那份漏了 4 类的压缩词表（C3 唯一真阳性）；仓根 `README.md` §十 删掉**停在 0010、已漂 6 篇**的 ADR 枚举（C3 抓不到它，只能这次手动清），改为目录指针；`CLAUDE.md` 第 1/6 条、`docs/requirements/README.md`、`docs/guides/项目管理-操作指南.md`（§3 锚点已迁走）、`docs/research/工具链-MCP与Skill地图.md`、两个 skill 的指针一并改齐。
- **修掉一处硬冲突**：`docs/README.md` 说治理「**三篇**」留根、`doc-filing/SKILL.md` 说「**两篇**」——现统一为**四篇**（加本次的 `文档规范.md`）。
- **命名词表追认现状**（用户拍板「改词表，不改文件名」，零改名、零死链）：`复盘`/`总览` 从「尾」改判为「**首**」（词表原写 `-复盘` 后缀，实际 5 篇全是 `复盘-XXX` 前缀，**一篇都没有**）；补录 `准则`/`原理`/`数据流`/`思维导图`；新增 `adr/` 正则、`reference/devhtml/` 豁免、版本期次尾巴自动剥离（`-v0.8.0`/`-W2-W4`/`-2026-09`）。
- `docs/README.md` 索引按目录分表重排，**最长行 822 → ≤200 字符**（那 822 字符是 16 条 ADR 摘要的第二份副本，摘要回归各 ADR 自身）；补上漏收的 `reference/知识飞轮路线-思维导图.md`。
- **[开发测试规范](docs/开发测试规范.md) §3.1 结算「活文档漂移」**：🔴 门禁待设计 → ✅ 已升级 🤖，并如实写明门禁**拦不住**的那半（大白话重写规则、索引里的数字断言过期），可粘贴复核命令落 [文档规范](docs/文档规范.md) §6.1。两条 🔴 欠账剩一条（「状态字段说谎」）。

> **2026-09-21 项目进度视图**（缘起：用户问「有进度仪表盘吗？加上项目管理计划表格」，随后追问「后期怎么维护」「能不能在页面上改」。需求侧 `R30`；决策与代价见 [ADR 0016](docs/adr/0016-in-app-progress-view.md)）：

### Added
- **「项目进度」视图**（侧栏新开「项目」组）：**计划两层**（Phase 1–4 / W0–W4）+ **完成度三层**（当期门禁 / 需求 / 周门）+ **置顶放弃线倒计时**。数据由 `GET /api/progress` 从作战板 §⓪②④⑤、需求台账 §4、作战板声明的周表、git log 派生——**页面上零手打数字**。今日页加一行摘要（让它来找你，治心法 §4 频率门）。复活 `[0.7.0]` 起就没消费者的 `.kpis/.kpi/.kv/.kl` 死 CSS。
- **`backend/clients/progress.py`**：markdown 解析层。**表头即契约**，对不上返回 `None` + note，**绝不猜、绝不静默填 0**；页面顶部自曝「某段解析失败」。CI 有 `test_progress_parses_the_current_real_board` 直接解析真实当期作战板，改坏表头 `pytest` 就红。
- **页面可写，但只开两处**：`POST /api/progress/{deviation,risk}`（§⑤ 偏离追加 / §④ 风险状态）。**§②③ 勾选刻意不开**——指南 §3 要求勾 `[x]` 前过 DoD 四款，一键勾选会架空它，而「计划宣称完成、无人逐条对过」正是这套机制要治的病。这是**本应用第一次写 git 跟踪的文件**（此前写盘全在 vault 与 `*.local.json`）：外科手术式改行 + 内容哈希前置条件（409 拒绝而非覆盖）+ 单元格转义（`|`→`\|`）+ 原子写，实测 `git diff` 为 `1 insertion(+)`。
- `.claude/plan/作战板-模板.md` + 指南 §4.1 六步换期清单：**换期＝新建一张板，代码一行不改**。

### Changed
- `usage_report` 抽出 `metrics()`：CLI 报表与页面吃**同一份数字**（两处各算一遍就会分叉，而「页面数字与真源不一致」是本视图预注册的放弃线之一）。报表加「进度页」列。
- `EVENTS` 增 `progress_open`（单向门，回记 ADR 0015/0016）。只在**明确手势**切到该视图时记，恢复上次标签不算。
- **拆掉 4 个换期即烂的点**：对表日曾写死 `2026-10-17` → 改从作战板头部解析并标 `deadlineSource`；周表路径曾写死文件名 → 改由作战板头部 `周表：[..](..)` 声明；作战板头部手抄的 `2/6`/`1/5` → 删（勾选框是唯一真源）；`board_path()` 的 `glob("作战板-*.md")` 排序取最后会把**模板**当成当期板（中文码位高于数字）→ 收紧为 `作战板-\d{4}-\d{2}.md`。
- 化石令牌 19 → 14，`FOSSIL_BASELINE` 随之下调锁住（新样式刻意启用了 `--space-2xs`/`--text-xs`/`--green-soft` 等 6 个化石）。
- 订正 `docs/planning/项目总览-需求与进度.md` §1.1 的过期表述：`cap`/`sess`/`ov` 并非「下架保留代码」，已于 `c7b14ad`（09-02）**彻底删除**。

### Fixed
- **真机走查抓到两个缺陷并修掉**：① 状态列 `✅🔧⏳🔴` 在无 emoji 字体的本机全渲染成**豆腐块**，而准则 §4 红线写明「emoji 绝不单独承载语义」——改为文字标签（完成/部分/未开始/推迟/高/中/低）；② 表格里漏出 `**粗体**` 与 `` `代码` `` 的字面量 markdown 语法——补行内渲染。
- 写侧往返 bug：`|` 转义成 `\|` 写入，读侧却按裸 `|` 切分，单元格被截断成「试写一条 \」且整张表多一列。读侧改为只在未转义处切分并反转义。

> ⚠️ **已知未修**：`.pg-*` 继承全站缺陷 **D2**（深色态正文实测 1.31:1 不可读）。非本批引入，已排期 W3 门禁补课（硬截止 10-15）。

> **2026-09-21 补执行层**（缘起：用户问「项目管理是不是没做好——具体安排、每天进度、完成度」；盘点判定**治理层过剩、执行层缺位**——24 篇计划里 22 篇零勾选框、112 条提交仅约 9 条可回指任务、`docs` 提交 29.5% 已超 `feat` 23.2%。需求侧记为 `R29`）：

### Added
- **[`docs/guides/项目管理-操作指南.md`](docs/guides/项目管理-操作指南.md)**：执行层规则真源——三层节拍（日＝产品自己的复盘框 / 周＝周五四问 / 期＝自评卡）、**DoD 四款**、**完成度三定义**（全部门禁计数，**不做工时估算**）、作战板五段用法、`Refs:` 回指、发版节奏、**本机制自身的放弃线**。
- **`.claude/plan/作战板-2026-09.md`**：当期数据载体（承诺基线 / 出口门禁 / 本周 ≤5 条任务 / 风险登记册 / 偏离记录）。归 `.claude/plan/` 不进 `docs/`，依 `docs/README.md` §3 的分工边界。**建板首日即核验出 W0 出口门禁实际只有 2/6**（原以为已完成）。
- **`usage_report` 工作构成段**（第五源 `git log`）：按 Conventional Commits type 分组，打出元工作（docs/chore/refactor/style/ci/build/test）占比，过半加 ⚠。**只提示不判红**——判红会变成新的假绿动力（同宪章禁 `|| true`）。`--no-mix` 可关。一人项目稀缺的是注意力不是工时，故「成本管理」这格量占比而非人天。新增 4 条测试，其中 `test_work_mix_classifies_conventional_commit_types` 是 `i18n` 这类带数字 type 被 `isalpha()` 扫进「其它」那个 bug 的回归锁。

### Changed
- `docs/版本管理规范.md`：新增 **§2.1 `Refs:` 回指**（commit body 尾行 `Refs: R28, W0-3`，可选不强制）与 **§4.1 发版节奏**（每个冲刺末发一版并打 tag，起点 `v0.11.0`，不追溯补旧 tag；触发信号＝`[Unreleased]` 堆 2 周以上或含 MINOR 级新增）。
- `CLAUDE.md` 加第 8 条指针；`docs/README.md` §4 加索引行 + 作战板归位说明；`docs/planning/复盘-dogfood冲刺-W2-W4.md` 周五仪式扩为**四问**（新增「作战板勾了几条」与「计划外几件 · 元工作是否过半」）。
- `docs/requirements/需求台账.md` v1.2：新增 `R29`，§4 补**需求完成度算式 16/23 = 70%**；`需求演进史.md` v1.3 追加对应条目。

### Fixed
- **订正 `[Unreleased]` 里「本机 crontab 两行」的不实陈述**（详见下方 W0 批次）——脚本已落地但调度从未接管。这正是本仓一直在治的「状态字段说谎」，只是这次说谎的是 CHANGELOG 自己。

> **2026-09-20 对表冲刺 W0**（缘起：用户问「规划接下来安排」；结论是待办表不是最强信号，9-17 自评卡总分 0 才是。计划见 `.claude/plan/对表冲刺-2026-09.md`，**这 4 周新增产品功能 = 0 个**）：

### Added
- **使用量埋点 + CLI 报表**（[ADR 0015](docs/adr/0015-usage-metering-local-jsonl.md)）：`POST /api/usage` → `usage.local.jsonl`（append-only、已 gitignore），`python -m backend.pipeline.usage_report` 四源交叉出表。行里只有 at/day/ev/cid/k，无任何自由文本；不进 `data.json`；不做统计视图。需求侧记为 `R28`。
- **`scripts/workbench.service`**：systemd --user 单元随仓走。此前后端**根本没常驻**，而 `recall.js` 在 `/api/kb/deposits` 失败时静默清空温故卡——今日页是空壳且不报错。
- **`backend/pipeline/vault_backup.py`**（缺省只提交不 push——vault 的 origin 是公开仓，推送不可逆）。⚠️ **订正（2026-09-21）**：原文写「+ 本机 crontab 两行（每小时 `local_refresh`、每天 22:30 备份）」，实测**两条 cron 均未挂上**——`crontab -l` 无本项目条目、`systemctl --user list-timers` 为 0、`local_refresh.log` 停在 09-20 15:03、`vault_backup` 从未产出日志。脚本已落地，**调度尚未接管**，对表冲刺 W0 出口门禁第 3 条因此未达成（见 `.claude/plan/作战板-2026-09.md` §②）。

### Fixed
- **D1 幽灵卡**：`list_deposits()` 从不校验 `relPath` 指向的文件还在不在。账本 append-only 而删卡发生在 Obsidian 里 → 已删的卡照样进蒸馏库与温故卡，且因从未复看被判 `overdue=99999` **永远排第一**，点开 404。改读侧不改写侧，MCP 的 `kb_deposits` 一并修好。
- **温故空态不再整块消失**、**D4 两处空态**（复盘卡复读待办文案 / 代办空态重复两行）。
- **D3 主按钮豆腐块**：➕💾📥🔍🕐 与番茄钟 ▶⏸ 迁内联 SVG，`util.js` 补 4 个 Feather path。
- **D8（新发现）**：`.sync-status` 是 nowrap 药丸而侧栏槽位仅 ~180px，warn 态文案溢出、压在主区页脚上；移动端早有截断兜底、桌面端漏了。正文缩短、完整原因进 `title`。
- **页脚不再断言「本机数据每小时自动同步」**——本机既无 cron 也无 runner，那是没有数据支撑的静态断言。新鲜度唯一真源是 `#syncStatus`。
- **时区**：本机系统是 America/Los_Angeles、使用者 shell/浏览器是 Asia/Shanghai，差 15 小时。systemd 单元加 `Environment=TZ`、crontab 加 `CRON_TZ` + 命令前缀 `TZ`。不修则 cron 写的 `sync.lastRun` 会让前端**永远显示「同步已停」**，22:30 的备份也会在 CST 次日 13:30 触发。


> **2026-09-20 契约收窄批次**（缘起：用户已不再使用 WorkBuddy，问「项目中还存在有关 workbuddy 相关数据获取？」）：

### Removed
- **本机 WorkBuddy 遥测数据线整条切除**，`data.json` 契约 **17 个顶层键 → 9 个**（删 `kpi` `skills` `sessions` `knowledge` `weekly` `status` `guide` `quickActions`）。这是本仓第一次**收窄**契约，属单向门，见 [`docs/adr/0013-drop-workbuddy-telemetry.md`](docs/adr/0013-drop-workbuddy-telemetry.md)。
  - 后端：`export_data.py` **584 → 97 行**（删 13 个采集函数与全部 WorkBuddy 路径常量，职责收窄为「聚合 7 个资讯源」）；`config.py` 删随之成孤儿的 `workspace()`/`ollama_exe()`/`disks()` 与 `IS_WIN`；`workbench.local.json.example` 删对应三键。
  - 前端：`normalizeData` 删 8 组兜底；**删 `renderFreshness` 与页脚 `#freshness`**——它显示的「skills 数据 今天 · 记忆库 今天」是假的，因为 `export_data` 把这两个时间戳**无条件**写成 `now`，与是否抓到数据无关；删「📌 今日完成」整块（`#revSessions`，恒空）；`net.js` 的 `WBData` typedef 收窄到 9 条；删 `.rev-h`/`.rev-list` 共 7 条失效 CSS 与只被它引用的 `--candy-cyan-soft` 令牌（不删令牌会让化石数 18→19 撞穿棘轮门禁）。
  - 为什么不是「惰性代码」而必须删：8 个 getter 缺数据时静默返回空壳且**不回读上一版 `data.json`**（与 7 个资讯源的 keep-last-good 相反），而 `main()` 每次原子覆盖整个文件——等于在任何没有 WorkBuddy 的机器上跑一次 `export_data`，就把这 8 个键清空。

### Changed
- **ADR 0010「北极星松绑」的口径补刷到长尾**（补记：`f9cd9bd`(09-10) 立 ADR 时只改了 4 个文件，两次都漏记 CHANGELOG）。把 backend docstring（`clients/agent.py`、`core/config.py`、`mcp/server.py`、`mcp/README.md`、`mcp/requirements.txt`）与 8 篇设计/指南/心法/路线图文档里残留的「零构建·零依赖·离线可跑 / 双击 `index.html`」统一改为「零构建 · 依赖极简且可撤回 · 本地起服务即可跑（离线优先）」。
  - [`docs/adr/0001`](docs/adr/0001-zero-build-north-star.md) 顶部挂「已被 0010 修订」横幅——此前从 0001 读进来的人会被旧口径误导，原文保留不改。
  - 两处不只是换词：`捕获收件箱-浏览器扩展-设计.md` 补齐「playwright 为何松绑后仍被禁」（属重依赖，不是 `vendor/` 钉版可撤回那一类）；`界面设计准则.md` §0 补「前端第三方库仅限 `vendor/` 下钉版随仓入库」。
  - 顺手修 [`docs/adr/0012`](docs/adr/0012-x-twitter-via-grok-cli.md) §代价 同一句里的自相矛盾（前半截已写「撞『依赖极简』」、后半截还写「仍零依赖离线可跑」）。
- 订正 `docs/README.md` §4 需求台账索引行：`R01–R26（✂5）` → `R01–R27（✂6）`（09-20 那次只更了 `adr/` 行）。
- `js/core/feeds.js` 两处空状态文案不再让用户「让 WorkBuddy 手动跑 `fetch_ai_daily.py`」，改为真实可用的 `python -m backend.pipeline.fetch_ai_daily`。
- `test_workbench.py` 的 `test_write_sync_status_preserves_fields` 改用契约内真实键 `generatedAt` 当「其余字段」样本（原用已删除的 `kpi`）。


> 详见 [`docs/planning/知识飞轮-路线图.md`](docs/planning/知识飞轮-路线图.md)。当前方向：**先把"蒸馏闭环"彻底跑顺**，再拓宽飞轮。

- **补完蒸馏闭环剩余摩擦**（候选）：捕获侧"从链接到卡尽量一步"（后端直跑蒸馏）；复用端"相关时浮现"（按 topic/tag 匹配，非仅时间驱动）。
- **Phase 2 · 灵感留存 + 备份**（候选）：随手记灵感 → Obsidian `灵感/日期/`；Obsidian 库纳入 git 自动备份（复用 self-hosted runner）。
- 温故卡复用状态从 localStorage 迁到卡片 frontmatter（跨端持久，需后端"更新已存笔记 frontmatter"能力）。

> **2026-09-03 止血批次**（工程帽半天，随后换产品帽 dogfood 一周，见 `.claude/plan/next-steps-dogfood-w1.md`）：

### Removed
- **`lite/` 轻量版分叉 + `vendor/xlsx.full.min.js`**：lite 与主站 58 处同名函数重复、其 xlsx 引用路径已断、无实际使用；881KB 的 xlsx 库仅被 lite 引用却随 Pages 整仓部署。PC-first 收敛的延续，见 [`docs/adr/0005`](docs/adr/0005-pc-first-drop-native-mobile.md) 修订。
- `scripts/run_refresh.vbs`（指向已不存在的仓库路径，属计划任务时代遗留）。

### Fixed
- **`bump_version.py` 资产清单漂移**：手写 `ASSETS` 含 4 个已删文件、漏 `js/features/inbox.js` 与 `js/core/platforms.js`——单独改这两个文件不会换 SW CACHE，客户端吃旧缓存，CI `--check` 检不出（清单本身错）。改为自动扫描 `js/**/*.js`/`css/`/`vendor/`/manifest/icons；`--check` 与 `apply` 同时校验 `sw.js` FILES 无遗漏、无幽灵条目（幽灵条目会让 `addAll` 404、新 SW 永远装不上）。
- **经验卡标题被改写**：`kb.save` 把清洗后的文件名当 `title` 写进 frontmatter 与 `_index.jsonl`，蒸馏库/温故卡显示成 `Codex-Claude-进阶必装的-10-个-…`。现 `title` 存用户原标题（加引号防冒号破坏 YAML），清洗名只留 `fileName`。
- 知识库视图 30s 自动刷新守卫读裸 `__view`（走查评审 T2），改读 `state.js` 镜像的 `window.__view`。
- `app.js` 僵尸：`switchTab` 纯转发别名（调用者改 `switchView`）、`backupExport/Import` 重复挂载。
- `scripts/` 去硬编码：`.cmd` 改读 `WB_PYTHON` 环境变量（不设则用 PATH 里的 python）；`setup_runner.ps1` 的 runner 目录改参数、清掉三台机器混杂的注释路径。

### Added
- `kb.save`/`list_deposits` 回归测试 ×3（飞轮唯一写路径此前零覆盖；含同名后缀、越界标题、非白名单 source）+ `bump_version` 扫描/FILES 校验/「新增模块必换 CACHE」测试 ×3。

> **2026-09-04 设计契约批次**（缘起：X 帖「先 design.md → 出效果图 → 再写代码」；回查 `styles.css` 全史 21 次提交 +1987/−888、08-26 单日四次换皮——准则写了没人查就漂，实测差距见 [`界面设计准则.md`](docs/design/界面设计准则.md) §2.1）：

### Added
- **`check_design_tokens.py` 令牌门禁进 CI**：引用未定义 CSS 变量（孤儿）直接红；化石令牌（定义了全仓无人引用）只许降不许升（棘轮基线 19）；裸 px 466 vs 令牌 57、硬编码 hex 22 行先只统计立基线。思路见 [`TECH_CHARTER.md`](docs/TECH_CHARTER.md) 维度三。
- **项目级 `CLAUDE.md`**（10 行纯指针）：agent 开工自动读到文档归位 / 宪章 / 界面准则(=DESIGN.md) / bump / 令牌门禁 / 心法。
- **效果图门禁**（准则 §6.0）：新视觉语言 / 新组件类 / 新布局骨架 → 先用 `artifact-design` 出一页 HTML 效果图存 `docs/reference/devhtml/` 过目，再碰 `styles.css`；沿用现成类的小改不触发；不替代走查。

### Changed
- 界面设计准则 v1.2 定位改「本仓的 DESIGN.md」，§0 订正 `frontend-design` 从未安装、HTML 产物实由内置 `artifact-design` 产出；开发心法总纲 v1.2 设计步补一行；选型账本 v1.6 §3 补「视觉契约先定 / 效果图门禁」两条做法与 Claude Design（未实测）；工具链地图 v1.4 设计规范「由谁强制」改为脚本。

---

## [0.10.0] · 2026-09-03 — 捕获层：浏览器扩展 + 收件箱上后端

> 补上飞轮**捕获环**：从"事后回工作台补录链接"改成"读帖当场选中一段 + 写下感悟"。
> 为什么这么做、三条候选路（Obsidian Web Clipper / 书签小工具 / 自研扩展）如何取舍，
> 见 [`docs/design/捕获收件箱-浏览器扩展-设计.md`](docs/design/捕获收件箱-浏览器扩展-设计.md) 与 [`docs/adr/0006`](docs/adr/0006-self-built-browser-extension-for-capture.md)。

### Added
- **浏览器扩展 `extension/`**（MV3，开发者模式 load unpacked，无需构建）：三个入口共用一个 shadow DOM 面板——四站选中即现浮按钮、右键菜单（**全站可用**，非四站靠 `scripting` 临时注入，知乎/公众号等文章页也能存）、工具栏 popup（快速存 + 端口/浮按钮设置 + 连接状态）。**零站点解析**：只用 `getSelection()`/`og:*`/`document.title`，不含任何平台专属 DOM 选择器，站点改版不会失效。
- **收件箱后端化**：`backend/clients/inbox.py` + 五路由（`GET /api/inbox`、`/api/inbox/ping`，`POST /api/inbox/add|update|delete`）。真源为仓根 `inbox.local.json`（gitignore），tmp+`os.replace` 原子写，文件损坏则备份 `.bak` 空启动。
- **摘录 + 感悟成对**（Readwise 式 highlight+annotation）：条目新增 `title/excerpt/note/source/updatedAt`；卡片渲染摘录引用块 + 感悟 + 来源角标（扩展/工作台）。
- **`→蒸馏` 内嵌摘录**：带摘录时蒸馏指令改为「据此提炼，无需再抓取页面」。**小红书/微博反爬抓不到正文的问题由"人工取材"绕过**——选中那段就是精华，这是本批次对飞轮的最大加成。
- **拖拽即存**：选中文字/链接拖到捕获卡即预填（`text/uri-list`/`text/plain`）。
- 平台枚举扩到 **微博 / 即刻**，并抽出共享模块 `js/core/platforms.js`（inbox 与 distill 共用，避免两处漂移）；`detectPlatform()` 支持无协议头链接。

### Changed
- **收件箱数据层改「API 优先 + 离线队列」**：后端可达走 API；不可达则写 localStorage 并标 `pending`，下次拉取成功自动补推——守住"离线可跑"北极星。
- `/api/inbox/*` 写端点加 **Origin 允许列表**（放行无 Origin、本机工作台、`chrome-extension://`，其余 403）。此前后端对 JSON 统一放 `ACAO:*`，任意网页可用简单请求写本地 API。
- `distillNew()` 支持预填（`url/platform/excerpt/note`），无参时行为不变。

### Fixed
> 以下三条由 chrome-devtools 全链路走查发现（2026-09-03）。

- **收件箱并发写会毁数据**（走查发现，最严重）：后端是 `ThreadingHTTPServer`，而前端补推用 `Promise.all` 并行、扩展也可能连点，于是多线程同时进 `add()` 的读-改-写：① 都写同一个 `.tmp`，先 `os.replace` 的把它移走、后者找不到源 → 返回「写入失败」(400)；② 各自基于旧快照覆写 → **静默丢条目**。实测无锁时 **25 条并发提交仅 0 条存活**，并把 `inbox.local.json` 写成非法 JSON 触发「损坏恢复」把数据清空。现全局锁包住读-改-写、tmp 名带 pid+线程 id、失败清理残留 tmp；补 2 条并发回归测试（已验证对旧代码会失败）。前端补推同时改为**串行**。
- **旧版遗留捕获永远上不了后端**：`_flush()` 只推带 `pending` 标记的条目，而升级前纯 localStorage 时代的条目没有该标记 → 既不上云也不在列表显示（联机后列表取自后端），等于静默消失。现队列内一切都视为「后端还没有的」全量补推，连接状态计数同步修正。
- **感悟文字重复显示**：工作台存的条目没有 `title`，卡片标题回退用感悟，而感悟行的去重比的是 `r.title`（空）没挡住 → 同一句话在标题和感悟行各出现一次。改为标题函数返回「取自哪个字段」，据此隐藏重复的摘录块/感悟行。
- `distillPickPlat` 重绘平台按钮时读不存在的 `p.emoji`（显示 `undefined`），改用 `icon(p.ic)`，与首次渲染一致。

---

## [0.9.1] · 2026-09-02 — 表现层修复：emoji→SVG + 深色侧栏 + 主题跟随系统

**思路**：PC-first 收敛后接着消化上一份走查评审的表现层 backlog（见 [`docs/design/工作台走查评审-v0.8.0.md`](docs/design/工作台走查评审-v0.8.0.md) 的 U1/U2/X2）。均为双向门小修，真机走查逐条验证（6 视图零 console error）。

### Fixed
- **X2 主题「跟随系统」颜色反转**：`_themeLight()` 在 system 模式下把「系统偏好深色」当作「浅色」返回（布尔取反 bug），导致系统偏好浅色时反显深色、从深色切「跟随系统」不生效。`!!` 改 `!`（`js/app.js`）。审计原猜「未清内联 override」为误诊——机制是 `body.light` class 切换，真因是这一处取反。
- **U2 深色模式侧边栏发白**：`.sidebar` 基础规则硬编码白色渐变（而基础规则=深色基线），深色下侧栏仍白。改用 `var(--panel)→var(--paper)` token 自适应（`css/styles.css`）。
- 顺带修 `#refreshBtn` 同步后丢 SVG 图标：`old` 用 `textContent` 捕获会剥掉图标 SVG，改 `innerHTML` 捕获/恢复（`js/app.js`）。

### Changed
- **U1 消灭 emoji 图标豆腐块**（本次最大观感修复）：知识库树（📁×81/📄×252）、模型管理（供应商徽标 + 🧠/➕/👁）、AI 助手（🧠/📥/📘/⚠️）、今日「更多工具」（🎬/💡/🧹）、顶栏时钟 🕐、同步/自检按钮与状态栏（⏳/✅/⚠️/❌/🔍）全部改内联描边 SVG。`js/core/util.js` 的 `ICONS` 新增 folder/film/eye/cpu/alertTriangle/check/clock，经典脚本（kb/model-manager）走已桥接的 `WB.ic`，ES 模块（dash/ai）直接 `import { ic }`。缺 emoji 字体的系统（如本 Linux/Chromium、许多服务器）不再满屏 □。dingbat 类符号（✓✕★☆）各系统基础字体均可渲染，保留不动。

---

## [0.9.0] · 2026-09-02 — PC-first 收敛：删移动端 + 删下架视图 + 清死代码

**思路**：战略转向「**先把 PC 端做扎实，功能成型后再回头做移动端**」。据此把上一阶段"下架但保留代码"的东西**彻底删除**，减少一人维护的垃圾代码与漂移面。移动端删除是方向级决策，见 [`docs/adr/0005-pc-first-drop-native-mobile.md`](docs/adr/0005-pc-first-drop-native-mobile.md)。

### Removed
- **移动端原生 + APK 两条交付**：删 `mobile/`（Flutter 原生 App）、`twa/`（Android TWA 壳）、`app-data.json`（移动云备份 blob）、`.github/workflows/build-apk.yml`、`scripts/build-apk.bat`、`scripts/grab-crash-log.bat`。**保留** PWA manifest/SW（桌面 PWA 用）与 `lite/`。
- **下架视图彻底删除**：能力速达 `cap`（`js/views/cap.js`）、系统状态 `ov`（`ov.js`）、动态 `sess`（`sess.js`）、课程表 `schedule`（`js/schedule.js` + `backend/pipeline/push_schedule.py` + `SCHEDULE_LOCAL_JSON`）——含各自 `#view-*` section、热力图弹窗、路由/导入/标题接线、专属 CSS。
- **死控件清理**：死快捷键 `/`（聚焦不存在的 `#q`）、死按钮 `#todayBtn` + `copyToday()`、无调用者的 `goKPI()`。
- **移动端 CSS 断点**：删 `@media(max-width:820px)` 侧栏→底栏、`@media(max-width:780px)`（先只做 PC 布局）；顺带清理约 140 行下架视图专属死 CSS。

### Changed
- `ghToken()`/`GH_REPO`/`GH_TOKEN_KEY`（同步/功能自检用）从已删的 `schedule.js` 迁入 `js/app.js`。
- 渲染异常/数据加载失败的兜底容器由已删的 `#col-cap` 改为 `.main` 顶部插卡。

### Fixed
- 消除每次加载都触发的 `schedule.json` 404（下架的 schedule.js 仍请求 GitHub raw）。
- 恢复全局隐藏 `#cmdbox`（复制指令的手动兜底框，原随 cap 视图消失），使复制命令兜底在所有视图可用。

> 消化了 [`docs/design/工作台走查评审-v0.8.0.md`](docs/design/工作台走查评审-v0.8.0.md) backlog 的 X1（移动端导航）/X3（死搜索）/X4（死按钮）/T1（schedule 404）/T3（孤儿视图）。

## [0.8.0] · 2026-09-01 — MVP 聚焦（9 视图 → 6）

**思路**：为跑通 **MVP**，把侧边栏收敛到「知识飞轮最窄闭环」这一条主线——只留飞轮五件（今日/资讯/知识库/蒸馏库/AI助手）+ 设置·模型管理。所有"看机器在干嘛"的**遥测类**视图（系统状态/动态/能力速达）对 MVP 是噪音，下架。延续 [`docs/design/产品-IA评审.md`](docs/design/产品-IA评审.md) 诊断（遥测四件套重叠）。这是**双向门**（design-principles 卡 5），故只下架、保留全部代码/数据，随时可恢复。

### Removed
- **系统状态 `ov`、动态 `sess`、能力速达 `cap` 从导航下架**：三者均属"看机器"遥测/工具，不推动知识在飞轮里流动。**js 文件、`#view-*` section、数据全部保留**（恢复只需在 `side-nav` 加回按钮）。
- 侧边栏由「今日 / 飞轮 / 工具 / 设置」四组收敛为「今日 / 飞轮 / 设置」三组。

### Fixed
- 历史标签兼容扩展：`localStorage.wb_tab` 为已下架视图（cap/sess/ov，及更早的 dash/stats/week/schedule）时统一重定向到今日（home），刷新不再卡在无导航入口的视图。
- 默认视图回落由 `cap` 改为 `home`（`renderActiveTab` 兜底）。

## [0.7.0] · 2026-08-31 — 信息架构重构（13 视图 → 9）

**思路**：落地 v0.6.0 的 [`docs/design/产品-IA评审.md`](docs/design/产品-IA评审.md) 提案——诊断出「信息架构过度碎片化 + 模块重叠 + 分组错配」，按**知识飞轮顺序**把侧边栏从 13 项收敛到 9 项（7 飞轮一等公民 + 2 设置），去重、去离题。原则：改动小 × 可逆 × 收益大先做（Nielsen 极简 / Krug 别让我思考 / DRY）。

### Changed
- **侧边栏重排为飞轮顺序**：今日 / 飞轮（资讯·知识库·蒸馏库·AI助手）/ 工具（能力速达·动态）/ 设置（模型管理·系统状态）。资讯从「能力」re-home 到「飞轮」输入端；模型管理 + 系统状态降级到「设置」。
- **今日 = 捕获+复盘中枢**：吸收原仪表盘的 速记 / 收藏 / 常用入口 / 快捷启动台四个交互件。
- **会话档案 → 动态**：吸收原「本周动态」为一张「本周变更」卡（含类型筛选）。

### Removed
- **仪表盘（dash）拆解下线**：交互件并入今日；KPI 指标条 + 今日速览（与系统状态/资讯重复）删除。
- **Skill 统计（stats）并入 能力速达**：TOP10 使用 + 分类分布移入 cap 侧栏（删 `js/views/stats.js`）。
- **本周动态（week）并入 动态**（删 `js/views/week.js`）。
- **系统状态**删「内容与知识生产」卡（与知识库重复）；其动作入口（新建笔记/蒸馏/搜索）改在**知识库**内提供。
- **课程表从导航下架**（`js/schedule.js` 与云端 `schedule.json` 代码/数据保留，可随时恢复入口）。

### Fixed
- 历史标签兼容：`localStorage.wb_tab` 为已下线视图（dash/stats/week/schedule）时自动重定向到承接者（home/cap/sess/home），刷新不再落空。

## [0.6.0] · 2026-08-31 — 产品/IA 评审 + 知识飞轮复用端

**思路**：界面视觉已修（见 v0.5.0），但用户仍觉"产品/模块设计不合理"。经 `/brainstorming` 确认主心骨=**个人知识飞轮**，并诊断"整条飞轮从没跑通"→ 采用**"先跑通一条最窄闭环"**策略（walking skeleton），选中**蒸馏闭环**、先攻**复用端**（存了不用是知识库头号死法）。详见 [`docs/design/产品-IA评审.md`](docs/design/产品-IA评审.md)、[`docs/design/温故复用-设计.md`](docs/design/温故复用-设计.md)。

### Added
- **今日「温故」卡**（`js/features/recall.js`）：旧蒸馏经验卡按简化间隔重复(Leitner-lite)每天在「今日」浮现，👍有用/✓已内化/打开三态反馈；复用 `/api/kb/deposits` 与 `distillOpen`，纯前端 + localStorage，零后端零依赖。
- `docs/design/产品-IA评审.md`：13 模块过度碎片化诊断（仅 5 个日用）+ 收敛到 ~7 的重构提案（Nielsen/Krug/design-principles）。
- `docs/research/需求澄清工具选型.md`：需求澄清工具选型对比（spec-kit/BMAD/brainstorming，真实热度 + 安全评级）。
- [`docs/research/工具链-MCP与Skill地图.md`](docs/research/工具链-MCP与Skill地图.md)：本项目用到的 MCP/Skill × 开发阶段复盘 + 换机复用手册（chrome-devtools MCP、/brainstorming、Spec-Kit、design-principles 等，含证据出处与安装/触发速查）。
- [`docs/research/Skill选型账本.md`](docs/research/Skill选型账本.md)：通用选型账本——软件开发各阶段（选型/全流程/前端/后端/测试）GitHub 优质 Skill/MCP/SDD 框架对比（gh api 实测 star 快照 + Snyk 安全红线 + 决策指引），面向任意项目/设备复用。
- `CHANGELOG.md` + `docs/版本管理规范.md`：建立版本管理体系。

### Fixed
- `distill.js` 4 处 `onclick` 漏外围引号（`fn(值)` 应为 `fn('值')`）——导致蒸馏库**筛选片/点卡开卡/平台选择**点击此前一直失效；已修并真机走查。

### Changed
- 知识飞轮路线图 / 项目总览回写本次方向共识。
- 工具链：本地引入 GitHub Spec-Kit 做需求澄清（`.specify/`、speckit 技能**不入库**，见 `.gitignore`）。

## [0.5.0] · 2026-08-31 — Phase 1 蒸馏库 + 界面优化

### Added
- **蒸馏库**视图（`js/views/distill.js`）：链接→skill 六维萃取→经验卡→落 Obsidian `蒸馏库/`，可筛选/检索；后端 `kb.save(extra)` + `GET /api/kb/deposits`（第 9 条 API）。(`6fb14d0`)
- `docs/design/界面设计准则.md`：codify 设计系统 v7 + 图标红线 + 新视图检查清单。(`d9d8380`)

### Changed
- 关键图标 emoji→内联 SVG（新增 `js/core/icons.js`；侧边栏 13 项迁移），修复缺 emoji 字体系统上的豆腐块。(`d9d8380`)

### Fixed
- 蒸馏库排版：补齐 10 个从未写 CSS 的类 + 全局 `.chip.on` 选中态（镜像 v7 现有组件）。(`d9d8380`)

## [0.4.0] · 2026-08-30 — 分层交付 + 文档化

### Changed
- 后端收敛为 `backend/{core,utils,clients,pipeline}` 分层 package；前端资源按类归位（`css/ js/ vendor/ icons/`）；本机脚本归 `scripts/`；Android/TWA 归 `twa/`。(`8f940dd` `360d4ee` `e392acc` `4c59646`)
- README 全面重写为分平台部署手册（大白话比喻）。(`6b180f0`)

### Added
- `docs/planning/知识飞轮-路线图.md` + `docs/planning/项目总览-需求与进度.md` + Phase1 计划。(`af8908b`)

## [0.3.0] · 2026-08-29 — ES Modules 零构建 + 类型化 + 治理

### Changed
- 前端从 2157 行巨石 IIFE 拆为浏览器原生 ES Modules（`core/` + `views/` + `features/`，零构建）。(`030d99a`…`3b58ff5`)

### Added
- JSDoc + `checkJs` 零构建类型化（覆盖 state/net 边界，CI `tsc --noEmit` 门禁）。(`bae05cc`)
- `docs/TECH_CHARTER.md`（技术宪章）+ 4 条 ADR（`docs/adr/`）。(`0087db7`)

### Fixed
- `state.js` 潜伏 bug：镜像 `window.__data/__view` + 暴露 `window.renderAI`。(`8db406f`)

## [0.2.0] · 2026-08-28 — 工程化硬化（P0/P1 重构）

### Changed
- 抽 `wb_config` 清除硬编码本机路径（换机可移植）；抽 `wb_common` 消除跨脚本重复；`server.py` 拆路由表 + 分层。(`0f6bcdf` `2335a3d` `e8f0329`)

### Added
- 缓存版本自动 bump（`bump_version.py`，CI 硬门禁）；CI 真正跑 flake8 + pytest。(`7bcea15`)

### Fixed
- `data.json` 原子写入，杜绝半写损坏导致前端白屏。(`4c70b36`)
- CI YAML 解析、GitHub Pages 自动启用。(`1f37760` `22b91bc`)

## [0.1.0] · 2026-08-27 — 初始工作台

### Added
- 侧边栏导航 + 首页聚焦今日代办/复盘；番茄钟；活动热力图。(`228759c`)
- AI 模型管理 + Supabase 云端配置 + 本地 Obsidian 知识库接入。(`7823757`)
- 设计系统 v6（冷色硬朗）→ v7（活力糖果圆润科技风）；深/浅/跟随系统三态主题。(`6238932`…`c6bed47`)
- Python CI（lint + tests）。(`e92f1c6`)

---

[Unreleased]: https://github.com/Zero-st/DailyWorkbench/compare/main...HEAD


### 2026-10-15 · 三项目协作最小接入

- 支持明确登记的Markdown/JSON来源并校验JSON对象、内容哈希；接入小红书原进度，保留原看板真源。
- 蒸馏表单新增复制研究交接，B站/YouTube交给数据抓取、小红书交给专题研究；新增YouTube平台识别。
- 固化最终职责方案、76分评估与减负条件；真实视频、后续归档/入口收拢及四个使用日仍待完成。

- 界面复验发现叶子模块可被HTTP启发式缓存复用，后端为JS/CSS/HTML补no-cache；深色蒸馏区域局部修正文字继承，Service Worker离线回退保留。
