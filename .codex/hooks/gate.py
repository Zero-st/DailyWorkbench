# -*- coding: utf-8 -*-
"""Codex Stop adapter: run the shared gate, return JSON, bound continuation."""

import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT = 120
MAX_OUTPUT = 1800


def run_gate(root=ROOT, timeout=TIMEOUT):
    """Run the project's single check list; never rewrite frontend assets."""
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    try:
        result = subprocess.run(
            [sys.executable, "check_all.py", "--check"], cwd=root,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=timeout, env=env,
        )
    except subprocess.TimeoutExpired:
        return False, "统一门禁超时：%s 秒未返回。" % timeout
    except OSError as exc:
        return False, "统一门禁无法执行：%s" % exc
    output = result.stdout.decode("utf-8", "replace").strip()
    if len(output) > MAX_OUTPUT:
        output = output[:MAX_OUTPUT] + "\n（已截断；请运行 python check_all.py --check 查看全文）"
    return result.returncode == 0, output


def evaluate(data, root=ROOT, timeout=TIMEOUT):
    """Stop is continued once; repeated failure stays visible without a loop."""
    ok, output = run_gate(root, timeout)
    if ok:
        return {}
    reason = (
        "DailyWorkbench 收尾门禁未通过。请修复本轮引入的问题后重新检查；"
        "既有问题或环境阻碍须明确报告，不得声称全绿。\n"
        "复现：python check_all.py --check\n" + output
    )
    if data.get("stop_hook_active"):
        return {"systemMessage": "再次检查仍未通过；防止循环，停止自动续轮。\n" + reason}
    return {"decision": "block", "reason": reason}


def main():
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict):
            raise ValueError("hook 输入必须是 JSON 对象")
    except (ValueError, OSError) as exc:
        payload = {"systemMessage": "Codex hook 输入无效，门禁未验证：%s" % exc}
    else:
        payload = evaluate(data)
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
