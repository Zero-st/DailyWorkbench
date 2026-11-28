# -*- coding: utf-8 -*-
"""Optional Codex guard: inspect input only; never execute the supplied command."""

import json
import re
import sys

# Match common global options such as git -C "repo path" push.
OPTIONS = r"(?:\s+(?:-[^\s]+|\"[^\"]*\"|'[^']*'|[^\s;&|]+))*?"
PATTERN = re.compile(
    r"\bgit" + OPTIONS + r"\s+(?:push\b|reset\s+--hard\b|"
    r"clean\s+-[^\s]*f|branch\s+-D\b|(?:checkout|restore)\s+\.(?:\s|$))"
)


def main():
    try:
        data = json.load(sys.stdin)
        command = data.get("tool_input", {}).get("command", "")
        if not isinstance(command, str):
            raise ValueError("command must be a string")
    except (ValueError, AttributeError) as exc:
        print("Git guard input invalid: %s" % exc, file=sys.stderr)
        return 2
    if PATTERN.search(command):
        print("BLOCKED: project Git guard matched a restricted command.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
