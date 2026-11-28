"""Read project snapshots and save them through a local CLI (ADR 0017).

Registered Markdown/JSON sources remain authoritative. This module validates shape and freshness,
not the truth of an agent's summary. HTTP exposes reads only.
"""
import hashlib
import json
import os
import re
import tempfile
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path, PureWindowsPath

from backend.core import config

SNAPSHOT = "project-progress.local.json"
PLAN = "daily-plan.local.json"
DRAFT = "daily-plan-draft.local.json"
SHANGHAI = timezone(timedelta(hours=8))
MAX_BYTES = 512 * 1024


class ProgressError(ValueError):
    """Actionable validation/conflict error; never includes private absolute paths."""


def now():
    return datetime.now(SHANGHAI).isoformat(timespec="seconds")


def today():
    return datetime.now(SHANGHAI).date().isoformat()


def _text(value, label, nullable=False):
    if nullable and value is None:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > 2000:
        raise ProgressError("invalid_" + label)
    return value.strip()


def _items(value, label, maximum=30):
    if not isinstance(value, list) or len(value) > maximum or any(not isinstance(x, dict) for x in value):
        raise ProgressError("invalid_" + label)
    return value


def _hash_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def _bytes(path):
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    except OSError:
        raise ProgressError("unreadable_file") from None
    if len(raw) > MAX_BYTES:
        raise ProgressError("file_too_large")
    return raw


def _hash(path):
    return _hash_bytes(_bytes(path)) if path.exists() else "missing"


def _json(path):
    try:
        value = json.loads(_bytes(path).decode("utf-8-sig"))
    except (UnicodeError, ValueError):
        raise ProgressError("invalid_json") from None
    if not isinstance(value, dict):
        raise ProgressError("invalid_json_object")
    return value


def _inside(root, rel):
    if (not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel
            or PureWindowsPath(rel).is_absolute() or Path(rel).is_absolute()
            or any(x in ("", ".", "..") for x in rel.split("/"))):
        raise ProgressError("path_not_allowed")
    path = (root / rel).resolve()
    if root not in path.parents:
        raise ProgressError("path_not_allowed")
    return path


def _output_path(root, name):
    candidate = root / name
    if candidate.is_symlink():
        raise ProgressError("path_not_allowed")
    return _inside(root, name)


def registry():
    """Validate entries independently, preserving healthy projects on partial failure."""
    try:
        raw = config.project_registry()
    except (ValueError, TypeError):
        return [], ["invalid_project_configuration"]
    if not isinstance(raw, list) or len(raw) > 50:
        return [], ["invalid_project_configuration"]
    out, errors, seen = [], [], set()
    for entry in raw:
        try:
            if not isinstance(entry, dict):
                raise ProgressError("invalid_project")
            pid = entry.get("id")
            if not isinstance(pid, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", pid) or pid in seen:
                raise ProgressError("invalid_or_duplicate_id")
            seen.add(pid)
            name = _text(entry.get("name"), "name")
            root_text = _text(entry.get("root"), "root")
            if not Path(root_text).is_absolute():
                raise ProgressError("root_must_be_absolute")
            root = Path(root_text).resolve()
            sources = entry.get("sources")
            if (not isinstance(sources, list) or not 1 <= len(sources) <= 50
                    or any(not isinstance(s, str) for s in sources) or len(set(sources)) != len(sources)):
                raise ProgressError("invalid_sources")
            for source in sources:
                _inside(root, source)
                if Path(source).suffix not in (".md", ".json"):
                    raise ProgressError("source_must_be_markdown_or_json")
            _output_path(root, SNAPSHOT)
            out.append({"id": pid, "name": name, "root": root, "sources": sources})
        except ProgressError as exc:
            errors.append("project_%d: %s" % (len(out) + len(errors) + 1, exc))
    return out, errors


def _project(pid):
    entries, _ = registry()
    for entry in entries:
        if entry["id"] == pid:
            return entry
    raise ProgressError("unknown_project")


def _sources(project):
    result = []
    for rel in project["sources"]:
        try:
            raw = _bytes(_inside(project["root"], rel))
            if rel.endswith(".json"):
                try:
                    value = json.loads(raw.decode("utf-8-sig"))
                except (UnicodeError, ValueError):
                    raise ProgressError("invalid_json") from None
                if not isinstance(value, dict):
                    raise ProgressError("invalid_json_object")
            digest = _hash_bytes(raw)
        except ProgressError as exc:
            raise ProgressError("source_unavailable: %s (%s)" % (rel, exc)) from None
        result.append({"path": rel, "hash": digest})
    return result


def inspect_project(pid):
    project = _project(pid)
    return {"id": pid, "hash": _hash(_output_path(project["root"], SNAPSHOT)), "sources": _sources(project)}


def _reference(value, project):
    ref = _text(value, "source")
    if ref.split("#", 1)[0] not in project["sources"]:
        raise ProgressError("source_not_registered")
    return ref


def _day(value):
    try:
        if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
            raise ValueError()
    except (ValueError, TypeError):
        raise ProgressError("invalid_date") from None
    return value


def _minutes(value, nullable=True):
    if nullable and value is None:
        return None
    if type(value) is not int or not 1 <= value <= 1440:
        raise ProgressError("invalid_minutes")
    return value


def _snapshot_input(payload, project):
    if not isinstance(payload, dict):
        raise ProgressError("invalid_snapshot")
    sources = _items(payload.get("sources"), "sources", 50)
    if [s.get("path") for s in sources] != project["sources"]:
        raise ProgressError("source_manifest_mismatch")
    for source in sources:
        if not isinstance(source.get("hash"), str) or not re.fullmatch(r"[0-9a-f]{64}", source["hash"]):
            raise ProgressError("invalid_source_hash")
    result = {"goal": _text(payload.get("goal"), "goal", True),
              "phase": _text(payload.get("phase"), "phase", True),
              "sources": [{"path": s["path"], "hash": s["hash"]} for s in sources]}
    deliveries = []
    for delivery in _items(payload.get("deliveries"), "deliveries"):
        if delivery.get("state") not in ("delivered", "verified"):
            raise ProgressError("invalid_delivery_state")
        verification = _text(delivery.get("verification"), "verification", True)
        if delivery["state"] == "verified" and not verification:
            raise ProgressError("verified_requires_evidence")
        deliveries.append({"title": _text(delivery.get("title"), "title"), "state": delivery["state"],
                           "verification": verification, "source": _reference(delivery.get("source"), project)})
    actions, ids = [], set()
    for action in _items(payload.get("nextActions"), "actions", 10):
        aid = _text(action.get("id"), "action_id")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", aid) or aid in ids:
            raise ProgressError("invalid_or_duplicate_action_id")
        ids.add(aid)
        if action.get("state") not in ("suggested", "confirmed"):
            raise ProgressError("invalid_action_state")
        deadline = action.get("deadline")
        actions.append({"id": aid, "title": _text(action.get("title"), "title"), "state": action["state"],
                        "source": _reference(action.get("source"), project),
                        "deadline": _day(deadline) if deadline is not None else None,
                        "minutes": _minutes(action.get("minutes"))})
    blockers = [{"text": _text(b.get("text"), "blocker"), "source": _reference(b.get("source"), project)}
                for b in _items(payload.get("blockers"), "blockers")]
    completion = payload.get("completion")
    if completion is not None:
        if (not isinstance(completion, dict) or type(completion.get("done")) is not int
                or type(completion.get("total")) is not int
                or not 0 <= completion["done"] <= completion["total"] or completion["total"] <= 0):
            raise ProgressError("invalid_completion")
        completion = {"done": completion["done"], "total": completion["total"],
                      "basis": _text(completion.get("basis"), "completion_basis"),
                      "source": _reference(completion.get("source"), project)}
    result.update(deliveries=deliveries, nextActions=actions, blockers=blockers, completion=completion)
    return result


def _read_project(project):
    item = {"id": project["id"], "name": project["name"], "hash": None,
            "status": "error", "issues": [], "snapshot": None}
    try:
        path = _output_path(project["root"], SNAPSHOT)
        item["hash"] = _hash(path)
        if item["hash"] == "missing":
            item.update(status="missing", issues=["snapshot_missing"])
            return item
        raw = _bytes(path)
        item["hash"] = _hash_bytes(raw)
        try:
            snap = json.loads(raw.decode("utf-8-sig"))
        except (ValueError, UnicodeError):
            raise ProgressError("invalid_json") from None
        if not isinstance(snap, dict) or snap.get("version") != 1 or snap.get("projectId") != project["id"]:
            raise ProgressError("invalid_snapshot_identity")
        normalized = _snapshot_input(snap, project)
        stamp = snap.get("generatedAt")
        try:
            parsed = datetime.fromisoformat(stamp)
            if parsed.tzinfo is None:
                raise ValueError()
        except (TypeError, ValueError):
            raise ProgressError("invalid_generated_at") from None
        normalized.update(version=1, projectId=project["id"], generatedAt=stamp)
        item.update(snapshot=normalized, status="fresh")
        try:
            current = _sources(project)
            for old, new in zip(normalized["sources"], current):
                if old != new:
                    item["issues"].append("source_changed: " + old["path"])
        except ProgressError as exc:
            item["issues"].append(str(exc))
        if item["issues"]:
            item["status"] = "stale"
    except ProgressError as exc:
        item["issues"].append(str(exc))
    return item


def get_projects():
    entries, errors = registry()
    return {"ok": True, "fetchedAt": now(), "projects": [_read_project(p) for p in entries], "errors": errors}


@contextmanager
def _lock(path):
    lock = path.with_name(path.name + ".lock")
    try:
        fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise ProgressError("write_locked: retry after the other writer finishes") from None
    except OSError:
        raise ProgressError("write_lock_failed") from None
    try:
        os.close(fd)
        yield
    finally:
        lock.unlink(missing_ok=True)


def _expect(path, expected):
    if not isinstance(expected, str) or expected != _hash(path):
        raise ProgressError("version_conflict: inspect and retry")


def _atomic(path, data):
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ProgressError("file_too_large")
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=str(path.parent), prefix=".project-progress-", suffix=".tmp", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(str(temp), str(path))
    except OSError:
        raise ProgressError("atomic_write_failed") from None
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def save_snapshot(pid, payload, expected):
    project = _project(pid)
    normalized = _snapshot_input(payload, project)
    path = _output_path(project["root"], SNAPSHOT)
    with _lock(path):
        _expect(path, expected)
        if normalized["sources"] != _sources(project):
            raise ProgressError("source_changed: inspect and reread source records")
        normalized.update(version=1, projectId=pid, generatedAt=now(), revision=uuid.uuid4().hex)
        _atomic(path, normalized)
    return _read_project(project)


def _plan_path(name):
    return _output_path(Path(config.ROOT).resolve(), name)


def _plan_actions(payload):
    main = payload.get("main")
    if not isinstance(main, dict):
        raise ProgressError("invalid_main_action")
    alternatives = _items(payload.get("alternatives"), "alternatives", 2)
    return [main] + alternatives


def _plan_input(payload):
    if not isinstance(payload, dict):
        raise ProgressError("invalid_plan")
    day = _day(payload.get("date"))
    if day != today():
        raise ProgressError("plan_must_be_today")
    weekly = _text(payload.get("weeklyGoal"), "weekly_goal")
    available = _minutes(payload.get("availableMinutes"), False)
    actions, seen = [], set()
    for ref in _plan_actions(payload):
        pid, aid = ref.get("projectId"), ref.get("actionId")
        if not isinstance(pid, str) or not isinstance(aid, str):
            raise ProgressError("invalid_plan_reference")
        if (pid, aid) in seen:
            raise ProgressError("duplicate_plan_action")
        seen.add((pid, aid))
        project = _read_project(_project(pid))
        if project["status"] != "fresh":
            raise ProgressError("project_not_fresh: " + pid)
        if ref.get("snapshotHash") != project["hash"]:
            raise ProgressError("snapshot_version_conflict: " + pid)
        action = next((a for a in project["snapshot"]["nextActions"] if a["id"] == aid), None)
        if action is None:
            raise ProgressError("unknown_action: " + pid)
        if not actions and action["minutes"] is not None and action["minutes"] > available:
            raise ProgressError("main_action_exceeds_available_time")
        actions.append({"projectId": pid, "actionId": aid, "snapshotHash": project["hash"],
                        "projectName": project["name"], "title": action["title"],
                        "reason": _text(ref.get("reason"), "reason"), "minutes": action["minutes"]})
    return {"version": 1, "date": day, "weeklyGoal": weekly, "availableMinutes": available,
            "main": actions[0], "alternatives": actions[1:]}


def _stored_plan(path, state, raw=None):
    if raw is None:
        data = _json(path)
    else:
        try:
            data = json.loads(raw.decode("utf-8-sig"))
        except (ValueError, UnicodeError):
            raise ProgressError("invalid_json") from None
        if not isinstance(data, dict):
            raise ProgressError("invalid_json_object")
    if data.get("version") != 1 or data.get("status") != state:
        raise ProgressError("invalid_plan_identity")
    _day(data.get("date"))
    _text(data.get("weeklyGoal"), "weekly_goal")
    _minutes(data.get("availableMinutes"), False)
    _text(data.get("savedAt"), "saved_at")
    seen = set()
    for ref in _plan_actions(data):
        for key in ("projectId", "actionId", "projectName", "title", "reason"):
            _text(ref.get(key), key)
        digest = ref.get("snapshotHash")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ProgressError("invalid_snapshot_hash")
        _minutes(ref.get("minutes"))
        pair = (ref["projectId"], ref["actionId"])
        if pair in seen:
            raise ProgressError("duplicate_plan_action")
        seen.add(pair)
    return data


def get_daily_plan():
    result = {"ok": True, "fetchedAt": now(), "today": today(), "hash": "missing",
              "draftHash": "missing", "plan": None, "draft": None, "issues": []}
    for field, name, state, hash_field in (("plan", PLAN, "confirmed", "hash"),
                                           ("draft", DRAFT, "draft", "draftHash")):
        try:
            path = _plan_path(name)
            if path.exists():
                raw = _bytes(path)
                result[hash_field] = _hash_bytes(raw)
                result[field] = _stored_plan(path, state, raw)
        except ProgressError as exc:
            result["issues"].append(field + ": " + str(exc))
    if result["plan"] and result["plan"].get("draftHash") == result["draftHash"]:
        result["draft"] = None
    current = {p["id"]: p for p in get_projects()["projects"]}
    for field in ("plan", "draft"):
        data = result[field]
        if not data:
            continue
        if data["date"] != result["today"]:
            result["issues"].append(field + "_date_outdated")
        for ref in _plan_actions(data):
            project = current.get(ref["projectId"])
            if not project or project["status"] != "fresh" or project["hash"] != ref["snapshotHash"]:
                result["issues"].append(field + "_reference_changed: " + ref["projectId"])
    return result


def save_draft(payload, expected):
    path = _plan_path(DRAFT)
    with _lock(path):
        _expect(path, expected)
        data = _plan_input(payload)
        data.update(status="draft", savedAt=now(), revision=uuid.uuid4().hex)
        _atomic(path, data)
    return get_daily_plan()


def confirm_plan(draft_hash, expected):
    """CLI only: caller must obtain explicit human confirmation of this exact draft."""
    path, draft_path = _plan_path(PLAN), _plan_path(DRAFT)
    with _lock(path), _lock(draft_path):
        _expect(path, expected)
        _expect(draft_path, draft_hash)
        draft = _stored_plan(draft_path, "draft")
        data = _plan_input(draft)
        data.update(status="confirmed", savedAt=now(), draftHash=draft_hash, revision=uuid.uuid4().hex)
        _atomic(path, data)
    return get_daily_plan()
