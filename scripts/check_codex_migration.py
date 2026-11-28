# -*- coding: utf-8 -*-
"""Read-only drift check for the independently adapted Codex project copy."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ".codex/migration.json"


def digest(path):
    """Normalize CRLF in UTF-8 text; preserve binary bytes across platforms."""
    raw = path.read_bytes()
    if b"\0" not in raw:
        try:
            raw = raw.decode("utf-8").replace("\r\n", "\n").encode("utf-8")
        except UnicodeError:
            pass
    return hashlib.sha256(raw).hexdigest()


def inventory(root, roots):
    files = set()
    for rel in roots:
        path = root / rel
        if path.is_file():
            files.add(rel)
        elif path.is_dir():
            for item in path.rglob("*"):
                if (item.is_file() and "__pycache__" not in item.parts
                        and item.suffix != ".pyc"):
                    files.add(item.relative_to(root).as_posix())
    return files


def check(root=ROOT):
    """Return findings without overwriting either the source or adapted copy."""
    manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8-sig"))
    if manifest.get("schema_version") != 1:
        raise ValueError("不支持的迁移清单版本")
    findings = []
    source_paths, target_paths = set(), set()
    for entry in manifest["files"]:
        for side in ("source", "target"):
            rel = entry.get(side)
            if rel is None:
                continue
            path = root / rel
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError("迁移路径超出仓库：%s" % rel)
            (source_paths if side == "source" else target_paths).add(rel)
            if not path.is_file():
                findings.append({"kind": side + "_missing", "path": rel})
            elif digest(path) != entry[side + "_sha256"]:
                findings.append({"kind": side + "_changed", "path": rel})
    for side, expected in (("source", source_paths), ("target", target_paths)):
        actual = inventory(root, manifest[side + "_roots"])
        for rel in sorted(actual - expected):
            findings.append({"kind": side + "_added", "path": rel})

    source_skills = {
        p.parent.name for p in (root / ".claude/skills").glob("*/SKILL.md")
    }
    target_skills = {
        p.parent.name for p in (root / ".agents/skills").glob("*/SKILL.md")
    }
    if source_skills != target_skills:
        findings.append({"kind": "skill_set_mismatch", "path": ".agents/skills"})
    for name in sorted(target_skills):
        entrypoint = root / ".agents/skills" / name / "SKILL.md"
        text = entrypoint.read_text(encoding="utf-8")
        head = text.split("---", 2)[1] if text.startswith("---") else ""
        if ("name: " + name) not in head or "description:" not in head:
            findings.append({"kind": "skill_metadata_invalid",
                             "path": entrypoint.relative_to(root).as_posix()})
        source = root / ".claude/skills" / name / "SKILL.md"
        if source.is_file() and "disable-model-invocation: true" in source.read_text(
                encoding="utf-8").split("---", 2)[1]:
            policy = entrypoint.parent / "agents/openai.yaml"
            if not policy.is_file() or "allow_implicit_invocation: false" not in (
                    policy.read_text(encoding="utf-8")):
                findings.append({"kind": "manual_policy_missing",
                                 "path": policy.relative_to(root).as_posix()})
    # A source referenced multiple times should produce one finding per side.
    unique = {(item["kind"], item["path"]): item for item in findings}
    return manifest, [unique[key] for key in sorted(unique)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="输出机器可读结果")
    args = parser.parse_args(argv)
    try:
        manifest, findings = check()
    except (OSError, ValueError, KeyError, IndexError) as exc:
        print("迁移清单无法校验：%s" % exc, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"ok": not findings, "skills": manifest["skill_count"],
                          "files": len(manifest["files"]), "findings": findings},
                         ensure_ascii=False))
    elif findings:
        for finding in findings:
            print("%s: %s" % (finding["kind"], finding["path"]))
        print("发现 %d 项差异；本命令未修改任何文件。请审阅，勿整包覆盖。" % len(findings))
    else:
        print("Codex 迁移副本完整：%d 个技能，%d 条文件记录，无未审阅差异。"
              % (manifest["skill_count"], len(manifest["files"])))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
