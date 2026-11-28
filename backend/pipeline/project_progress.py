"""Local progress protocol. Run python -m backend.pipeline.project_progress --help."""
import argparse
import json
import sys

from backend.clients import projects


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="Read all registered project snapshots")
    inspect = sub.add_parser("inspect", help="Read source hashes before reading and summarizing the source files")
    inspect.add_argument("project")
    save = sub.add_parser("snapshot", help="Save a source-backed snapshot after updating original records")
    save.add_argument("project")
    save.add_argument("--input", required=True, help="UTF-8 JSON input file")
    save.add_argument("--expected", required=True, help="Previously inspected snapshot hash or missing")
    draft = sub.add_parser("draft", help="Save a proposal; does not replace the confirmed plan")
    draft.add_argument("--input", required=True)
    draft.add_argument("--expected", required=True, help="Current draftHash or missing")
    sub.add_parser("plan", help="Read confirmed plan, draft and freshness")
    confirm = sub.add_parser("confirm", help="Only after the user explicitly approves the displayed draft")
    confirm.add_argument("--draft-hash", required=True)
    confirm.add_argument("--expected", required=True, help="Current confirmed plan hash or missing")
    args = parser.parse_args(argv)
    try:
        payload = None
        if args.command in ("snapshot", "draft"):
            with open(args.input, "r", encoding="utf-8-sig") as stream:
                raw = stream.read(projects.MAX_BYTES + 1)
            if len(raw.encode("utf-8")) > projects.MAX_BYTES:
                raise projects.ProgressError("input_too_large")
            payload = json.loads(raw)
        if args.command == "list":
            result = projects.get_projects()
        elif args.command == "inspect":
            result = projects.inspect_project(args.project)
        elif args.command == "snapshot":
            result = projects.save_snapshot(args.project, payload, args.expected)
        elif args.command == "draft":
            result = projects.save_draft(payload, args.expected)
        elif args.command == "confirm":
            result = projects.confirm_plan(args.draft_hash, args.expected)
        else:
            result = projects.get_daily_plan()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (projects.ProgressError, OSError, ValueError) as exc:
        # OS exception strings contain local paths; keep those out of shared logs.
        error = str(exc) if isinstance(exc, projects.ProgressError) else "invalid_or_unreadable_input"
        print(json.dumps({"ok": False, "error": error}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
