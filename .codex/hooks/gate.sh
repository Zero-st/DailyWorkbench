#!/usr/bin/env bash
# POSIX entry: retain stdin for gate.py; resolve paths from the Git root.
ROOT=$(git rev-parse --show-toplevel) || exit 2
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
CANDIDATES=("${WB_PYTHON:-}" "$ROOT/.venv/bin/python" "$ROOT/venv/bin/python" python3 python)
FALLBACK=""
for candidate in "${CANDIDATES[@]}"; do
  [ -z "$candidate" ] && continue
  command -v "$candidate" >/dev/null 2>&1 || [ -x "$candidate" ] || continue
  "$candidate" -c 'import sys' >/dev/null 2>&1 || continue
  [ -z "$FALLBACK" ] && FALLBACK="$candidate"
  if "$candidate" -c 'import pytest' >/dev/null 2>&1; then
    exec "$candidate" "$ROOT/.codex/hooks/gate.py"
  fi
done
if [ -n "$FALLBACK" ]; then
  exec "$FALLBACK" "$ROOT/.codex/hooks/gate.py"
fi
hookInput=$(cat)
if [[ "$hookInput" =~ \"stop_hook_active\"[[:space:]]*:[[:space:]]*true ]]; then
  printf '%s\n' '{"systemMessage":"Python unavailable; Codex gate not verified. No further automatic continuation."}'
else
  printf '%s\n' '{"decision":"block","reason":"Python unavailable; Codex gate not verified."}'
fi
