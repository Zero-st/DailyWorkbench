"""Multi-project progress through the public file/CLI and HTTP boundaries; no network AI."""
import json
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import threading
import shutil
import subprocess
import os

import pytest

from backend.clients import projects
from backend.core import config
from backend.server import Handler
from backend import server as server_module


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    roots = [tmp_path / "code", tmp_path / "research"]
    for root in roots:
        root.mkdir()
        (root / "record.md").write_text("接口已交付；真实样本待验收。", encoding="utf-8")
    (roots[0] / ".git").mkdir()
    monkeypatch.setattr(config, "ROOT", str(tmp_path))
    monkeypatch.setattr(server_module, "ROOT", str(tmp_path))
    monkeypatch.setattr(config, "project_registry", lambda: [
        {"id": "code", "name": "开发", "root": str(roots[0]), "sources": ["record.md"]},
        {"id": "research", "name": "研究", "root": str(roots[1]), "sources": ["record.md"]},
    ])
    return roots


def payload(project_id):
    inspected = projects.inspect_project(project_id)
    return {
        "goal": "验证真实样本", "phase": "待验收",
        "sources": inspected["sources"],
        "deliveries": [{"title": "媒体接口", "state": "delivered",
                        "verification": "离线测试通过，真实样本待验证", "source": "record.md"}],
        "nextActions": [{"id": "sample", "title": "提供真实样本", "state": "suggested",
                         "source": "record.md", "deadline": None, "minutes": 30}],
        "blockers": [{"text": "缺真实样本", "source": "record.md"}],
        "completion": None,
    }


def test_snapshot_keeps_delivery_and_acceptance_distinct_without_git(sandbox):
    result = projects.save_snapshot("research", payload("research"), "missing")
    assert result["status"] == "fresh"
    snap = result["snapshot"]
    assert snap["deliveries"][0]["state"] == "delivered"
    assert "待验证" in snap["deliveries"][0]["verification"]
    assert snap["completion"] is None
    assert snap["nextActions"][0]["state"] == "suggested"
    assert sandbox[1].joinpath("record.md").read_text(encoding="utf-8").startswith("接口已交付")
    assert len(projects.get_projects()["projects"]) == 2


def test_changed_source_is_stale_and_stale_input_is_rejected(sandbox):
    inp = payload("code")
    first = projects.save_snapshot("code", inp, "missing")
    sandbox[0].joinpath("record.md").write_text("新增阻塞", encoding="utf-8")
    item = projects.get_projects()["projects"][0]
    assert item["status"] == "stale"
    assert "record.md" in " ".join(item["issues"])
    with pytest.raises(projects.ProgressError, match="source_changed"):
        projects.save_snapshot("code", inp, first["hash"])


def test_registered_json_is_a_source_and_change_requires_rereading(sandbox, monkeypatch):
    source = sandbox[1] / "progress.json"
    source.write_text('{"tasks": [{"id": "A05", "status": "已批准"}]}', encoding="utf-8")
    monkeypatch.setattr(config, "project_registry", lambda: [
        {"id": "research", "name": "小红书研究", "root": str(sandbox[1]),
         "sources": ["record.md", "progress.json"]},
    ])
    inp = payload("research")
    inp["nextActions"][0]["source"] = "progress.json#A05"
    saved = projects.save_snapshot("research", inp, "missing")
    assert saved["status"] == "fresh"
    assert saved["snapshot"]["sources"][1]["path"] == "progress.json"
    source.write_text('{"tasks": [{"id": "A05", "status": "受阻"}]}', encoding="utf-8")
    assert projects.get_projects()["projects"][0]["status"] == "stale"
    with pytest.raises(projects.ProgressError, match="source_changed"):
        projects.save_snapshot("research", inp, saved["hash"])


@pytest.mark.parametrize("raw", ['{"tasks":', '[]', '\\xff'])
def test_broken_registered_json_has_a_specific_error_and_keeps_other_projects(sandbox, monkeypatch, raw):
    source = sandbox[1] / "progress.json"
    source.write_text('{"tasks": []}', encoding="utf-8")
    registry = config.project_registry()
    registry[1]["sources"].append("progress.json")
    monkeypatch.setattr(config, "project_registry", lambda: registry)
    projects.save_snapshot("code", payload("code"), "missing")
    saved = projects.save_snapshot("research", payload("research"), "missing")
    source.write_text(raw, encoding="utf-8")
    with pytest.raises(projects.ProgressError, match="source_unavailable: progress.json.*invalid_json"):
        projects.inspect_project("research")
    results = projects.get_projects()["projects"]
    assert results[0]["status"] == "fresh"
    assert results[1]["status"] == "stale"
    assert results[1]["snapshot"] == saved["snapshot"]
    assert "progress.json" in results[1]["issues"][0]


def test_only_one_concurrent_writer_can_use_the_same_version(sandbox):
    inp = payload("code")

    def write():
        try:
            projects.save_snapshot("code", inp, "missing")
            return "saved"
        except projects.ProgressError:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: write(), range(2)))
    assert sorted(results) == ["conflict", "saved"]
    assert not list(sandbox[0].glob("*.lock"))
    assert not list(sandbox[0].glob("*.tmp"))


def test_unchanged_payload_still_advances_the_write_version(sandbox):
    inp = payload("code")
    first = projects.save_snapshot("code", inp, "missing")
    second = projects.save_snapshot("code", inp, first["hash"])
    assert second["hash"] != first["hash"]
    with pytest.raises(projects.ProgressError, match="version_conflict"):
        projects.save_snapshot("code", inp, first["hash"])


def test_failed_atomic_replace_retains_previous_snapshot_and_releases_lock(sandbox, monkeypatch):
    inp = payload("code")
    saved = projects.save_snapshot("code", inp, "missing")
    before = sandbox[0].joinpath(projects.SNAPSHOT).read_bytes()

    def fail_replace(*_args):
        raise OSError("simulated filesystem failure")

    monkeypatch.setattr(projects.os, "replace", fail_replace)
    with pytest.raises(projects.ProgressError, match="atomic_write_failed"):
        projects.save_snapshot("code", inp, saved["hash"])
    assert sandbox[0].joinpath(projects.SNAPSHOT).read_bytes() == before
    assert not list(sandbox[0].glob("*.lock"))
    assert not list(sandbox[0].glob("*.tmp"))


def plan_payload():
    snap = projects.get_projects()["projects"][0]
    return {"date": projects.today(), "weeklyGoal": "完成真实验证", "availableMinutes": 60,
            "main": {"projectId": "code", "actionId": "sample", "snapshotHash": snap["hash"],
                     "reason": "服务本周目标，30 分钟可推进"}, "alternatives": []}


def test_draft_requires_explicit_confirmation_and_never_replaces_confirmed_plan(sandbox):
    projects.save_snapshot("code", payload("code"), "missing")
    draft = projects.save_draft(plan_payload(), "missing")
    assert projects.get_daily_plan()["plan"] is None
    confirmed = projects.confirm_plan(draft["draftHash"], "missing")
    assert confirmed["plan"]["status"] == "confirmed"
    assert confirmed["draft"] is None
    next_draft = plan_payload()
    next_draft["weeklyGoal"] = "另一个目标"
    projects.save_draft(next_draft, draft["draftHash"])
    current = projects.get_daily_plan()
    assert current["draft"]["weeklyGoal"] == "另一个目标"
    assert current["plan"]["weeklyGoal"] == "完成真实验证"
    assert current["plan"]["main"]["title"] == "提供真实样本"


def test_confirmation_rejects_changed_source_and_changed_draft(sandbox):
    saved = projects.save_snapshot("code", payload("code"), "missing")
    draft = projects.save_draft(plan_payload(), "missing")
    with pytest.raises(projects.ProgressError, match="version_conflict"):
        projects.confirm_plan("a" * 64, "missing")
    sandbox[0].joinpath("record.md").write_text("新事实", encoding="utf-8")
    with pytest.raises(projects.ProgressError, match="project_not_fresh"):
        projects.confirm_plan(draft["draftHash"], "missing")
    assert saved["hash"] == projects.get_projects()["projects"][0]["hash"]
    assert projects.get_daily_plan()["plan"] is None


def test_cross_day_and_snapshot_changes_are_visible_on_confirmed_plan(sandbox, monkeypatch):
    saved = projects.save_snapshot("code", payload("code"), "missing")
    draft = projects.save_draft(plan_payload(), "missing")
    projects.confirm_plan(draft["draftHash"], "missing")
    monkeypatch.setattr(projects, "today", lambda: "2099-01-01")
    current = projects.get_daily_plan()
    assert "plan_date_outdated" in current["issues"]
    assert current["plan"]["date"] != current["today"]
    inp = payload("code")
    inp["phase"] = "新阶段"
    projects.save_snapshot("code", inp, saved["hash"])
    assert "plan_reference_changed: code" in projects.get_daily_plan()["issues"]
    with pytest.raises(projects.ProgressError, match="plan_must_be_today"):
        projects.confirm_plan(draft["draftHash"], current["hash"])


@pytest.mark.parametrize("rel", ["../outside.md", "C:/secret.md", "/secret.md", "sub/../../secret.md", "sub\\secret.md"])
def test_registered_sources_cannot_escape_project_root(sandbox, monkeypatch, rel):
    monkeypatch.setattr(config, "project_registry", lambda: [
        {"id": "bad", "name": "bad", "root": str(sandbox[0]), "sources": [rel]}])
    result = projects.get_projects()
    assert result["projects"] == []
    assert "path_not_allowed" in result["errors"][0]
    with pytest.raises(projects.ProgressError, match="unknown_project"):
        projects.inspect_project("bad")


def test_missing_and_corrupt_projects_do_not_hide_healthy_ones(sandbox):
    assert projects.get_projects()["projects"][1]["status"] == "missing"
    projects.save_snapshot("code", payload("code"), "missing")
    sandbox[1].joinpath(projects.SNAPSHOT).write_text("{bad json", encoding="utf-8")
    result = projects.get_projects()
    assert [p["status"] for p in result["projects"]] == ["fresh", "error"]
    assert "invalid_json" in result["projects"][1]["issues"]
    sandbox[0].joinpath("record.md").unlink()
    assert projects.get_projects()["projects"][0]["status"] == "stale"


def test_bad_counts_evidence_and_unregistered_references_are_rejected(sandbox):
    inp = payload("code")
    inp["deliveries"][0].update(state="verified", verification=None)
    with pytest.raises(projects.ProgressError, match="verified_requires_evidence"):
        projects.save_snapshot("code", inp, "missing")
    inp = payload("code")
    inp["nextActions"][0]["source"] = "unregistered.md"
    with pytest.raises(projects.ProgressError, match="source_not_registered"):
        projects.save_snapshot("code", inp, "missing")
    inp = payload("code")
    inp["completion"] = {"done": 2, "total": 1, "basis": "任务", "source": "record.md"}
    with pytest.raises(projects.ProgressError, match="invalid_completion"):
        projects.save_snapshot("code", inp, "missing")


def test_plan_limits_one_main_two_alternatives_and_known_actions(sandbox):
    projects.save_snapshot("code", payload("code"), "missing")
    data = plan_payload()
    data["alternatives"] = [data["main"]] * 3
    with pytest.raises(projects.ProgressError, match="invalid_alternatives"):
        projects.save_draft(data, "missing")
    data["alternatives"] = [data["main"]]
    with pytest.raises(projects.ProgressError, match="duplicate_plan_action"):
        projects.save_draft(data, "missing")
    data["alternatives"] = []
    data["main"]["actionId"] = "no-such-action"
    with pytest.raises(projects.ProgressError, match="unknown_action"):
        projects.save_draft(data, "missing")
    data = plan_payload()
    data["availableMinutes"] = 10
    with pytest.raises(projects.ProgressError, match="exceeds_available_time"):
        projects.save_draft(data, "missing")


def test_snapshot_symlink_outside_root_is_rejected(sandbox, tmp_path):
    outside = tmp_path / "outside.json"
    outside.write_text("private", encoding="utf-8")
    try:
        sandbox[0].joinpath(projects.SNAPSHOT).symlink_to(outside)
    except OSError:
        pytest.skip("OS does not allow unprivileged symlinks")
    with pytest.raises(projects.ProgressError, match="path_not_allowed|unknown_project"):
        projects.save_snapshot("code", payload("code"), "missing")
    assert outside.read_text(encoding="utf-8") == "private"


@pytest.fixture
def http_server(sandbox):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_port
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def request(port, method, path, headers=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=3)
    connection.request(method, path, headers=headers or {})
    response = connection.getresponse()
    body = response.read()
    result = response.status, dict(response.getheaders()), body
    connection.close()
    return result


def test_http_reads_only_registered_projects_and_does_not_enable_cross_origin_read(http_server, sandbox):
    projects.save_snapshot("code", payload("code"), "missing")
    for endpoint in ("/api/projects", "/api/daily-plan"):
        status, headers, raw = request(http_server, "GET", endpoint)
        assert status == 200
        assert json.loads(raw)["ok"]
        assert "Access-Control-Allow-Origin" not in headers
        assert str(sandbox[0]).encode() not in raw
        assert request(http_server, "GET", endpoint, {"Origin": "https://evil.example"})[0] == 403
        assert request(http_server, "GET", endpoint, {"Host": "evil.example"})[0] == 403
        assert request(http_server, "GET", endpoint + "?path=../secret")[0] == 400
        assert request(http_server, "POST", endpoint)[0] == 404
    before = sandbox[0].joinpath(projects.SNAPSHOT).read_bytes()
    request(http_server, "GET", "/api/projects")
    assert sandbox[0].joinpath(projects.SNAPSHOT).read_bytes() == before


def test_retired_content_and_ai_routes_return_404_without_side_effects(http_server, sandbox, monkeypatch):
    before = {p: p.read_bytes() for root in sandbox for p in root.iterdir() if p.is_file()}

    def forbid_process(*args, **kwargs):
        pytest.fail("retired routes must not start processes")

    monkeypatch.setattr(server_module.subprocess, "run", forbid_process)
    paths = ["/api/models", "/api/kb/tree", "/api/kb/note?path=test.md", "/api/kb/search",
             "/api/kb/deposits", "/api/kb/save", "/api/inbox", "/api/inbox/ping",
             "/api/inbox/add", "/api/inbox/update", "/api/inbox/delete", "/api/chat", "/api/agent"]
    for path in paths:
        for method in ("GET", "HEAD", "POST"):
            assert request(http_server, method, path)[0] == 404, (method, path)
    assert request(http_server, "GET", "/api/projects")[0] == 200
    assert request(http_server, "GET", "/api/daily-plan")[0] == 200
    assert before == {p: p.read_bytes() for root in sandbox for p in root.iterdir() if p.is_file()}


@pytest.mark.parametrize("scenario,status", [
    ("missing", "missing"), ("corrupt", "error"), ("changed", "stale"), ("no_actions", "fresh"),
])
def test_http_refresh_reports_pilot_anomalies_without_writing_or_hiding_peers(
        http_server, sandbox, monkeypatch, scenario, status):
    projects.save_snapshot("code", payload("code"), "missing")
    inp = payload("research")
    if scenario == "no_actions":
        inp["nextActions"] = []
    if scenario != "missing":
        projects.save_snapshot("research", inp, "missing")
    if scenario == "corrupt":
        sandbox[1].joinpath(projects.SNAPSHOT).write_text("{broken", encoding="utf-8")
    if scenario == "changed":
        sandbox[1].joinpath("record.md").write_text("原记录新增事实，旧快照不能重签", encoding="utf-8")
    before = {p: p.read_bytes() for root in sandbox for p in root.iterdir() if p.is_file()}

    def forbid_write(*_args):
        pytest.fail("HTTP refresh must never save or regenerate snapshots")

    monkeypatch.setattr(projects, "_atomic", forbid_write)
    for _ in range(2):
        code, _, raw = request(http_server, "GET", "/api/projects")
        assert code == 200
        peers, pilot = json.loads(raw)["projects"]
        assert peers["status"] == "fresh" and peers["id"] == "code"
        assert pilot["status"] == status and pilot["id"] == "research"
        if scenario == "changed":
            assert pilot["issues"] == ["source_changed: record.md"]
            assert pilot["snapshot"]["phase"] == "待验收"
        if scenario == "no_actions":
            assert pilot["snapshot"]["nextActions"] == []
        if scenario in ("missing", "corrupt"):
            assert pilot["snapshot"] is None
    after = {p: p.read_bytes() for root in sandbox for p in root.iterdir() if p.is_file()}
    assert before == after


@pytest.mark.parametrize("name", [projects.SNAPSHOT, projects.PLAN, projects.DRAFT, "workbench.local.json"])
def test_static_requests_cannot_bypass_private_json_routes(http_server, name):
    for method in ("GET", "HEAD"):
        assert request(http_server, method, "/" + name)[0] == 403
        assert request(http_server, method, "/" + name + ".lock")[0] == 403
        assert request(http_server, method, "/" + name.replace(".", "%2E"))[0] == 403
        assert request(http_server, method, "/.project-progress-test.tmp")[0] == 403


def test_static_modules_revalidate_instead_of_using_heuristic_http_freshness(http_server, sandbox):
    root = sandbox[0].parent
    module = root / "module.js"
    module.write_text("export const handoff = 'old';", encoding="utf-8")
    status, headers, raw = request(http_server, "GET", "/module.js")
    assert status == 200
    assert headers.get("Cache-Control") == "no-cache"
    module.write_text("export const handoff = 'new';", encoding="utf-8")
    assert b"'new'" in request(http_server, "GET", "/module.js")[2]


def test_cli_saves_snapshot_but_draft_command_does_not_confirm(sandbox, tmp_path, capsys):
    from backend.pipeline.project_progress import main
    path = tmp_path / "input.json"
    path.write_text(json.dumps(payload("code")), encoding="utf-8")
    assert main(["snapshot", "code", "--input", str(path), "--expected", "missing"]) == 0
    capsys.readouterr()
    path.write_text(json.dumps(plan_payload()), encoding="utf-8")
    assert main(["draft", "--input", str(path), "--expected", "missing"]) == 0
    saved = json.loads(capsys.readouterr().out)
    assert saved["plan"] is None and saved["draft"]["status"] == "draft"
    assert main(["confirm", "--draft-hash", saved["draftHash"], "--expected", "missing"]) == 0
    assert json.loads(capsys.readouterr().out)["plan"]["status"] == "confirmed"
    assert main(["snapshot", "code", "--input", str(path), "--expected", "missing"]) == 2
    assert json.loads(capsys.readouterr().err)["ok"] is False


def test_frontend_progress_public_rendering():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node unavailable; browser QA still required")
    result = subprocess.run([node, "scripts/test_project_progress.mjs"],
                            cwd=os.path.dirname(__file__), capture_output=True, timeout=15)
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")


def test_today_local_public_behaviors():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node unavailable; browser QA still required")
    result = subprocess.run([node, "scripts/test_today.mjs"],
                            cwd=os.path.dirname(__file__), capture_output=True, timeout=15)
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")


def test_worker_upgrade_discards_retired_assets_and_keeps_last_data():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node unavailable; browser QA still required")
    result = subprocess.run([node, "scripts/test_retirement_cache.mjs"],
                            cwd=os.path.dirname(__file__), capture_output=True, timeout=15)
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")


def test_news_rendering_and_history_survive_tool_retirement():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node unavailable; browser QA still required")
    result = subprocess.run([node, "scripts/test_info_retirement.mjs"],
                            cwd=os.path.dirname(__file__), capture_output=True, timeout=15)
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
