# -*- coding: utf-8 -*-
"""Behavioral checks for Codex hooks and independently maintained copies."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from scripts import check_codex_migration as migration

ROOT = Path(__file__).resolve().parent


def load_hook():
    spec = importlib.util.spec_from_file_location(
        "codex_stop_gate", ROOT / ".codex/hooks/gate.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def gate_repo(tmp_path, code):
    root = tmp_path / "repo with spaces"
    root.mkdir()
    (root / "check_all.py").write_text(code, encoding="utf-8")
    return root


def test_stop_pass_and_failure_use_real_shared_gate(tmp_path):
    gate = load_hook()
    root = gate_repo(tmp_path, "import sys\nprint('failure evidence')\nsys.exit(1)\n")
    failed = gate.evaluate({}, root)
    assert failed["decision"] == "block"
    assert "failure evidence" in failed["reason"]
    (root / "check_all.py").write_text("print('OK')\n", encoding="utf-8")
    assert gate.evaluate({}, root) == {}


def test_repeated_failure_is_reported_without_continuation_loop(tmp_path):
    gate = load_hook()
    root = gate_repo(tmp_path, "import sys\nprint('still red')\nsys.exit(1)\n")
    result = gate.evaluate({"stop_hook_active": True}, root)
    assert "decision" not in result
    assert "still red" in result["systemMessage"]
    (root / "check_all.py").write_text("print('OK')\n", encoding="utf-8")
    assert gate.evaluate({"stop_hook_active": True}, root) == {}


def test_timeout_and_missing_check_are_failures(tmp_path):
    gate = load_hook()
    root = gate_repo(tmp_path, "import time\ntime.sleep(10)\n")
    result = gate.evaluate({}, root, timeout=0.1)
    assert result["decision"] == "block"
    assert "超时" in result["reason"]
    (root / "check_all.py").unlink()
    assert gate.evaluate({}, root)["decision"] == "block"


def migration_repo(tmp_path):
    for rel, content in {
        ".claude/skills/demo/SKILL.md": "---\nname: demo\ndescription: Demo\n---\nsource\n",
        ".agents/skills/demo/SKILL.md": "---\nname: demo\ndescription: Demo\n---\nadapted\n",
        ".claude/skills/demo/resource.txt": "resource\n",
        ".agents/skills/demo/resource.txt": "resource\n",
    }.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    entries = []
    for name in ("SKILL.md", "resource.txt"):
        source = ".claude/skills/demo/" + name
        target = ".agents/skills/demo/" + name
        entries.append({"source": source, "source_sha256": migration.digest(tmp_path / source),
                        "target": target, "target_sha256": migration.digest(tmp_path / target)})
    manifest = {
        "schema_version": 1, "skill_count": 1, "files": entries,
        "source_roots": [".claude/skills"], "target_roots": [".agents/skills"],
    }
    (tmp_path / ".codex").mkdir()
    (tmp_path / migration.MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
    return tmp_path


def test_intentional_adaptation_passes_and_check_never_writes(tmp_path):
    root = migration_repo(tmp_path)
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert migration.check(root)[1] == []
    assert before == {p: p.read_bytes() for p in before}


@pytest.mark.parametrize("side", ["source", "target"])
def test_checker_reports_changes_and_new_files_on_either_side(tmp_path, side):
    root = migration_repo(tmp_path)
    prefix = ".claude" if side == "source" else ".agents"
    path = root / prefix / "skills/demo/SKILL.md"
    path.write_text(path.read_text(encoding="utf-8") + "new\n", encoding="utf-8")
    (path.parent / "new.txt").write_text("new resource", encoding="utf-8")
    findings = migration.check(root)[1]
    assert {"kind": side + "_changed", "path": prefix + "/skills/demo/SKILL.md"} in findings
    assert {"kind": side + "_added", "path": prefix + "/skills/demo/new.txt"} in findings


def test_checker_reports_missing_resource_and_manual_policy(tmp_path):
    root = migration_repo(tmp_path)
    (root / ".agents/skills/demo/resource.txt").unlink()
    source = root / ".claude/skills/demo/SKILL.md"
    source.write_text(source.read_text(encoding="utf-8").replace(
        "description: Demo\n", "description: Demo\ndisable-model-invocation: true\n"
    ), encoding="utf-8")
    findings = migration.check(root)[1]
    assert {"kind": "target_missing", "path": ".agents/skills/demo/resource.txt"} in findings
    assert any(item["kind"] == "manual_policy_missing" for item in findings)


def test_hash_is_stable_across_git_line_endings(tmp_path):
    first, second = tmp_path / "lf.txt", tmp_path / "crlf.txt"
    first.write_bytes("你好\ntext\n".encode("utf-8"))
    second.write_bytes("你好\r\ntext\r\n".encode("utf-8"))
    assert migration.digest(first) == migration.digest(second)


def test_all_project_skills_keep_source_resources_and_manual_policy():
    names = {p.name for p in (ROOT / ".claude/skills").iterdir() if p.is_dir()}
    assert names == {p.name for p in (ROOT / ".agents/skills").iterdir() if p.is_dir()}
    assert len(names) == 25
    assert not names.intersection({"archify", "baoyu-url-to-markdown", "find-skills"})
    for name in names:
        source, target = ROOT / ".claude/skills" / name, ROOT / ".agents/skills" / name
        for item in source.rglob("*"):
            if item.is_file() and "__pycache__" not in item.parts and item.suffix != ".pyc":
                assert (target / item.relative_to(source)).is_file(), str(item)
        source_text = (source / "SKILL.md").read_text(encoding="utf-8")
        if "disable-model-invocation: true" in source_text.split("---", 2)[1]:
            policy = (target / "agents/openai.yaml").read_text(encoding="utf-8")
            assert "allow_implicit_invocation: false" in policy


def test_hook_launchers_from_subdirectory_with_space_paths(tmp_path):
    git = shutil.which("git")
    if not git:
        pytest.skip("Git unavailable")
    root = gate_repo(tmp_path, "print('OK')\n")
    subprocess.run([git, "init", "--quiet", str(root)], check=True)
    dest = root / ".codex/hooks"
    shutil.copytree(ROOT / ".codex/hooks", dest)
    subdir = root / "nested folder"
    subdir.mkdir()
    venv = root / "python with spaces"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip",
                    "--system-site-packages", str(venv)], check=True, timeout=30)
    interpreter = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    env = dict(os.environ, WB_PYTHON=str(interpreter), PYTHONUTF8="1")
    if os.name == "nt":
        launcher = shutil.which("powershell.exe")
        command = [launcher, "-NoProfile", "-ExecutionPolicy", "Bypass",
                   "-Command", "& (Join-Path (git rev-parse --show-toplevel) '.codex/hooks/gate.ps1')"]
    else:
        launcher = shutil.which("bash")
        command = [launcher, "-c", 'bash "$(git rev-parse --show-toplevel)/.codex/hooks/gate.sh"']
    if not launcher:
        pytest.skip("Platform shell unavailable")
    result = subprocess.run(command, cwd=subdir, env=env, input="{}",
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {}


@pytest.mark.skipif(os.name != "nt", reason="Windows launcher fallback")
@pytest.mark.parametrize("repeated", [False, True])
def test_windows_missing_python_is_visible_and_bounded(tmp_path, repeated):
    root = gate_repo(tmp_path, "print('OK')\n")
    git, launcher = shutil.which("git"), shutil.which("powershell.exe")
    if not git or not launcher:
        pytest.skip("Windows tools unavailable")
    subprocess.run([git, "init", "--quiet", str(root)], check=True)
    dest = root / ".codex/hooks"
    shutil.copytree(ROOT / ".codex/hooks", dest)
    env = dict(os.environ, PATH=str(Path(git).parent), WB_PYTHON="")
    result = subprocess.run(
        [launcher, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(dest / "gate.ps1")],
        cwd=root, env=env, input=json.dumps({"stop_hook_active": repeated}),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert "not verified" in payload.get("systemMessage", payload.get("reason", ""))
    assert ("decision" in payload) is not repeated


@pytest.mark.parametrize("command,blocked", [
    ("git status", False), ("git diff", False), ("git push origin main", True),
    ('git -C "repo with spaces" push', True), ("git reset --hard", True),
    ("git clean -fd", True), ("git branch -D old", True), ("git restore .", True),
])
def test_optional_guard_only_inspects_input(command, blocked):
    script = ROOT / ".agents/skills/git-guardrails-claude-code/scripts/block-dangerous-git.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps({"tool_input": {"command": command}}),
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == (2 if blocked else 0)
