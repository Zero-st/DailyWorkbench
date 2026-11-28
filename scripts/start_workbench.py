"""Start the local workbench and its dedicated Edge through the shared tool."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
import urllib.request


URL = "http://127.0.0.1:8899"
SHARED_VERSIONS = ("1.0.0", "1.0.1")


class LaunchError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def _timeout_service_state(base_url):
    """Distinguish an unused loopback port from an unresponsive listener."""
    try:
        address = urlsplit(base_url)
        if address.scheme != "http" or address.hostname != "127.0.0.1" or address.port is None:
            return "occupied"
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind(("127.0.0.1", address.port))
        return "unavailable"
    except (OSError, ValueError):
        # A conflict or uncertain permission result must not start another server.
        return "occupied"


def probe_service(root, base_url=URL):
    """Require this checkout's index plus the read-only project response."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(base_url + "/index.html", timeout=1) as response:
            actual = response.read(2 * 1024 * 1024 + 1)
        if actual != (root / "index.html").read_bytes():
            return "occupied"
        with opener.open(base_url + "/api/projects", timeout=1) as response:
            raw = response.read(2 * 1024 * 1024 + 1)
        projects = json.loads(raw)
        return "ready" if isinstance(projects, dict) and isinstance(projects.get("projects"), list) else "occupied"
    except HTTPError:
        return "occupied"
    except URLError as exc:
        if isinstance(exc.reason, ConnectionRefusedError) or getattr(exc.reason, "winerror", None) == 10061:
            return "unavailable"
        if isinstance(exc.reason, TimeoutError):
            return _timeout_service_state(base_url)
        return "occupied"
    except TimeoutError:
        return _timeout_service_state(base_url)
    except (OSError, ValueError, TypeError):
        return "occupied"


def load_browser_module(root):
    shared_home = os.environ.get("DEDICATED_BROWSER_HOME")
    if not shared_home:
        pointer = root / "browser-launcher.local.json"
        if not pointer.is_file():
            raise LaunchError("SHARED_BROWSER_CONFIG_MISSING")
        try:
            value = json.loads(pointer.read_text("utf-8-sig"))
            if (not isinstance(value, dict) or set(value) != {"version", "shared_home"}
                    or type(value["version"]) is not int or value["version"] != 1):
                raise ValueError()
            shared_home = value["shared_home"]
        except (OSError, ValueError, TypeError):
            raise LaunchError("SHARED_BROWSER_CONFIG_INVALID") from None
    if not isinstance(shared_home, str) or not Path(shared_home).is_absolute():
        raise LaunchError("SHARED_BROWSER_CONFIG_INVALID")
    module_path = Path(shared_home) / "dedicated_edge.py"
    if not module_path.is_file():
        raise LaunchError("SHARED_BROWSER_NOT_FOUND")
    spec = importlib.util.spec_from_file_location("workbench_shared_edge", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if getattr(module, "__version__", None) not in SHARED_VERSIONS:
        raise LaunchError("SHARED_BROWSER_VERSION_MISMATCH")
    return module


def start_workbench(root, check_only=False):
    state = probe_service(root)
    if state == "occupied":
        return {"status": "blocked", "code": "WORKBENCH_PORT_OCCUPIED", "url": URL + "/index.html"}
    if check_only and state == "unavailable":
        return {"status": "blocked", "code": "WORKBENCH_NOT_RUNNING", "server_started": False}
    try:
        browser = load_browser_module(root)
        config = browser.load_config(root, root / "config/workbench-browser.json")
        started = False
        if state == "unavailable":
            log = browser.contained(root, Path(".private/browser/server.log"))
            log.parent.mkdir(parents=True, exist_ok=True)
            interpreter = Path(sys.executable)
            if interpreter.name.lower() == "pythonw.exe":
                interpreter = interpreter.with_name("python.exe")
                if not interpreter.is_file():
                    raise LaunchError("BACKEND_PYTHON_NOT_FOUND")
            with log.open("ab") as output:
                process = subprocess.Popen(
                    [str(interpreter), "-X", "utf8", "-m", "backend.server", "8899"],
                    cwd=root, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            started = True
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                state = probe_service(root)
                if state == "ready":
                    break
                if process.poll() is not None or state == "occupied":
                    break
                time.sleep(.25)
            if state != "ready":
                if process.poll() is None:
                    process.terminate()
                return {"status": "blocked", "code": "WORKBENCH_START_FAILED", "log": str(log)}
        result = browser.launch(config, mode="desktop", check_only=check_only, open_existing=not check_only)
        return {**result, "server_started": started, "server_status": "ready", "url": URL + "/index.html"}
    except LaunchError as exc:
        return {"status": "blocked", "code": str(exc)}
    except (OSError, ValueError, ImportError, AttributeError, TypeError):
        return {"status": "failed", "code": "WORKBENCH_LAUNCH_CONFIG_ERROR"}
    except Exception as exc:
        # Shared EdgeError intentionally carries no browser contents or credentials.
        return {"status": "blocked", "code": getattr(exc, "code", "WORKBENCH_LAUNCH_FAILED")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    result = start_workbench(Path(__file__).resolve().parents[1], check_only=args.check_only)
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result.get("status") == "ready" else 2


if __name__ == "__main__":
    raise SystemExit(main())
