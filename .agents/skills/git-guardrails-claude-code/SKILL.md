---
name: git-guardrails-claude-code
description: 为 Codex 或 Claude Code 配置项目级 Git 安全 hook，拦截 push、reset --hard、clean、branch -D 等操作。仅在用户要求安装或调整 Git 护栏时使用；迁移此技能本身不启用拦截。
---

# 配置 Git 护栏

## Codex 分支（当前宿主默认）

默认仅本项目；用户明确要求全局才写用户配置。先确认用户要拦截的范围，
保留既有授权，不把所有 Git 操作都禁止。以下 Claude 分支仅用于明确指定 Claude 的任务。

1. 将本技能的 scripts/block-dangerous-git.py 复制到仓库 .codex/hooks/。
2. 合并到 .codex/hooks.json 的 hooks.PreToolUse 数组，保留已有 Stop 及其他 hooks。
   matcher 用 Bash，type 用 command，timeout 用 30。
3. POSIX command 使用 python3 "$(git rev-parse --show-toplevel)/.codex/hooks/block-dangerous-git.py"。
   Windows commandWindows 使用 powershell.exe -NoProfile -Command
   "& python (Join-Path (git rev-parse --show-toplevel) '.codex/hooks/block-dangerous-git.py')"。
   已设置 WB_PYTHON 或虚拟环境时沿用本项目 gate 启动器的解释器选择方式，
   不固化本机路径。
4. 使用模拟 stdin 验证拦截，不实际执行危险命令；git status 应放行。
   此脚本仅提供常见命令护栏，不是完整 shell 安全边界。
5. 报告新增定义，并指引用户在 Codex /hooks 审阅与信任；未经信任不能宣称已生效。

本次兼容迁移只安装技能与脚本，不注册 PreToolUse hook。

配置一个 `PreToolUse` hook,在 Claude 真正执行危险 git 命令之前把它拦截并阻止掉。

## 会被拦截的命令

- `git push`(含所有变体,包括 `--force`)
- `git reset --hard`
- `git clean -f` / `git clean -fd`
- `git branch -D`
- `git checkout .` / `git restore .`

被拦截时,Claude 会看到一条消息,告诉它没有权限执行这些命令。

## 步骤

### 1. 先问清楚安装范围

问用户:装到**仅本项目**(`.claude/settings.json`)还是**全部项目**(`~/.claude/settings.json`)?

### 2. 复制 hook 脚本

内置脚本在:[scripts/block-dangerous-git.sh](scripts/block-dangerous-git.sh)

按选定的范围,把它复制到对应位置:

- **本项目**:`.claude/hooks/block-dangerous-git.sh`
- **全局**:`~/.claude/hooks/block-dangerous-git.sh`

用 `chmod +x` 给它加上可执行权限。

### 3. 把 hook 加进 settings

加到对应的 settings 文件里:

**本项目**(`.claude/settings.json`):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/block-dangerous-git.sh"
          }
        ]
      }
    ]
  }
}
```

**全局**(`~/.claude/settings.json`):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "~/.claude/hooks/block-dangerous-git.sh"
          }
        ]
      }
    ]
  }
}
```

如果 settings 文件已经存在,把这个 hook 合并进已有的 `hooks.PreToolUse` 数组里,不要覆盖掉其他配置。

### 4. 问要不要自定义

问用户要不要给拦截清单加减模式(pattern)。按需求编辑复制过去的那份脚本。

### 5. 验证

跑一个简单测试:

```bash
echo '{"tool_input":{"command":"git push origin main"}}' | <脚本路径>
```

应该以退出码 2 结束,并往 stderr 打印一条 `BLOCKED` 消息。
