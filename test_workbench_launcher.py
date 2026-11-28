"""Workbench startup identity and local shared-tool configuration contracts."""
import contextlib
import io
import json
from urllib.error import URLError
from unittest.mock import Mock, patch

import pytest

from scripts import start_workbench as launcher


@contextlib.contextmanager
def service(index=b"workbench", projects=b'{"projects": []}'):
    # Stub the HTTP boundary so the unified gate does not open network sockets.
    opener = Mock()
    opener.open.side_effect = lambda url, **_kwargs: io.BytesIO(
        index if url.endswith("/index.html") else projects)
    with patch.object(launcher.urllib.request, "build_opener", return_value=opener):
        yield "http://127.0.0.1:18899"


def test_existing_matching_workbench_is_ready(tmp_path):
    (tmp_path / "index.html").write_bytes(b"workbench")
    with service() as url:
        assert launcher.probe_service(tmp_path, url) == "ready"


def test_occupied_port_with_other_content_is_not_reused(tmp_path):
    (tmp_path / "index.html").write_bytes(b"workbench")
    with service(index=b"other application") as url:
        assert launcher.probe_service(tmp_path, url) == "occupied"
    with service(projects=b'{"other": []}') as url:
        assert launcher.probe_service(tmp_path, url) == "occupied"


def test_missing_local_service_is_reported(tmp_path):
    (tmp_path / "index.html").write_bytes(b"workbench")
    opener = Mock()
    opener.open.side_effect = URLError(ConnectionRefusedError())
    with patch.object(launcher.urllib.request, "build_opener", return_value=opener):
        assert launcher.probe_service(tmp_path) == "unavailable"


@pytest.mark.parametrize("wrapped", [False, True])
@pytest.mark.parametrize("port_available", [False, True])
def test_http_timeout_distinguishes_unused_port_from_busy_listener(tmp_path, wrapped, port_available):
    (tmp_path / "index.html").write_bytes(b"workbench")
    opener = Mock()
    opener.open.side_effect = URLError(TimeoutError()) if wrapped else TimeoutError()
    with patch.object(launcher.urllib.request, "build_opener", return_value=opener), \
            patch.object(launcher.socket, "socket") as socket_factory:
        if not port_available:
            socket_factory.return_value.__enter__.return_value.bind.side_effect = OSError("port busy")
        expected = "unavailable" if port_available else "occupied"
        assert launcher.probe_service(tmp_path) == expected


def test_shared_home_prefers_environment_over_project_pointer(tmp_path, monkeypatch):
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "dedicated_edge.py").write_text("__version__ = '1.0.0'\n", encoding="utf-8")
    (tmp_path / "browser-launcher.local.json").write_text(
        json.dumps({"version": 1, "shared_home": str(tmp_path / "missing")}), encoding="utf-8")
    monkeypatch.setenv("DEDICATED_BROWSER_HOME", str(shared))
    assert launcher.load_browser_module(tmp_path).__version__ == "1.0.0"


def test_shared_home_missing_does_not_fall_back_to_default_browser(tmp_path, monkeypatch):
    monkeypatch.delenv("DEDICATED_BROWSER_HOME", raising=False)
    with pytest.raises(launcher.LaunchError, match="SHARED_BROWSER_CONFIG_MISSING"):
        launcher.load_browser_module(tmp_path)


def test_check_only_never_starts_backend_or_creates_private_state(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, "probe_service", lambda *_args: "unavailable")
    with patch.object(launcher.subprocess, "Popen") as start:
        result = launcher.start_workbench(tmp_path, check_only=True)
    assert result["status"] == "blocked"
    assert result["code"] == "WORKBENCH_NOT_RUNNING"
    assert not (tmp_path / ".private").exists()
    start.assert_not_called()


def test_port_conflict_does_not_launch_backend_or_browser(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, "probe_service", lambda *_args: "occupied")
    with patch.object(launcher.subprocess, "Popen") as start:
        result = launcher.start_workbench(tmp_path)
    assert result["code"] == "WORKBENCH_PORT_OCCUPIED"
    start.assert_not_called()


def test_missing_deployed_shared_file_is_reported(tmp_path, monkeypatch):
    monkeypatch.setenv('DEDICATED_BROWSER_HOME', str(tmp_path / 'missing-tool'))
    monkeypatch.setattr(launcher, 'probe_service', lambda *_args: 'ready')
    with patch.object(launcher.subprocess, 'Popen') as start:
        result = launcher.start_workbench(tmp_path)
    assert result['code'] == 'SHARED_BROWSER_NOT_FOUND'
    start.assert_not_called()


def test_pointer_rejects_boolean_version(tmp_path, monkeypatch):
    monkeypatch.delenv('DEDICATED_BROWSER_HOME', raising=False)
    (tmp_path / 'browser-launcher.local.json').write_text(
        json.dumps({'version': True, 'shared_home': str(tmp_path)}), encoding='utf-8')
    with pytest.raises(launcher.LaunchError, match='SHARED_BROWSER_CONFIG_INVALID'):
        launcher.load_browser_module(tmp_path)


def browser_stub(root):
    browser = Mock()
    browser.contained.side_effect = lambda _root, path: root / path
    browser.launch.return_value = {'status': 'ready', 'launched': False}
    return browser


def test_ready_server_is_reused_without_starting_a_second_backend(tmp_path, monkeypatch):
    browser = browser_stub(tmp_path)
    monkeypatch.setattr(launcher, 'probe_service', lambda *_args: 'ready')
    monkeypatch.setattr(launcher, 'load_browser_module', lambda *_args: browser)
    with patch.object(launcher.subprocess, 'Popen') as start:
        result = launcher.start_workbench(tmp_path, check_only=True)
    assert result['status'] == 'ready'
    assert result['server_started'] is False
    browser.launch.assert_called_once_with(
        browser.load_config.return_value, mode='desktop', check_only=True, open_existing=False)
    start.assert_not_called()


def test_absent_backend_waits_for_identity_before_launching_browser(tmp_path, monkeypatch):
    browser = browser_stub(tmp_path)
    monkeypatch.setattr(launcher, 'load_browser_module', lambda *_args: browser)
    with patch.object(launcher, 'probe_service', side_effect=['unavailable', 'ready']), \
            patch.object(launcher.subprocess, 'Popen') as start:
        result = launcher.start_workbench(tmp_path)
    assert result['server_started'] is True
    assert result['status'] == 'ready'
    assert start.call_args.args[0][-3:] == ['-m', 'backend.server', '8899']
    assert start.call_args.kwargs['cwd'] == tmp_path
    browser.launch.assert_called_once()


def test_failed_backend_start_only_terminates_its_own_child(tmp_path, monkeypatch):
    browser = browser_stub(tmp_path)
    monkeypatch.setattr(launcher, 'load_browser_module', lambda *_args: browser)
    with patch.object(launcher, 'probe_service', side_effect=['unavailable', 'occupied']), \
            patch.object(launcher.subprocess, 'Popen') as start:
        start.return_value.poll.return_value = None
        result = launcher.start_workbench(tmp_path)
    assert result['code'] == 'WORKBENCH_START_FAILED'
    start.return_value.terminate.assert_called_once_with()
    browser.launch.assert_not_called()


@pytest.mark.parametrize("version", ["1.0.0", "1.0.1"])
def test_shared_patch_versions_are_compatible(tmp_path, monkeypatch, version):
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "dedicated_edge.py").write_text(
        f"__version__ = {version!r}\n", encoding="utf-8")
    monkeypatch.setenv("DEDICATED_BROWSER_HOME", str(shared))
    assert launcher.load_browser_module(tmp_path).__version__ == version


def test_unknown_shared_version_remains_blocked(tmp_path, monkeypatch):
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "dedicated_edge.py").write_text("__version__ = '1.1.0'\n", encoding="utf-8")
    monkeypatch.setenv("DEDICATED_BROWSER_HOME", str(shared))
    with pytest.raises(launcher.LaunchError, match="SHARED_BROWSER_VERSION_MISMATCH"):
        launcher.load_browser_module(tmp_path)


def test_windowed_entry_starts_backend_with_same_environment_console_python(tmp_path, monkeypatch):
    browser = browser_stub(tmp_path)
    console = tmp_path / 'python.exe'
    console.touch()
    monkeypatch.setattr(launcher.sys, 'executable', str(tmp_path / 'pythonw.exe'))
    monkeypatch.setattr(launcher, 'load_browser_module', lambda *_args: browser)
    with patch.object(launcher, 'probe_service', side_effect=['unavailable', 'ready']), \
            patch.object(launcher.subprocess, 'Popen') as start:
        result = launcher.start_workbench(tmp_path)
    assert result['status'] == 'ready'
    assert start.call_args.args[0][0] == str(console)
    assert start.call_args.kwargs['stdin'] == launcher.subprocess.DEVNULL
    assert start.call_args.kwargs['creationflags'] == getattr(launcher.subprocess, 'CREATE_NO_WINDOW', 0)
