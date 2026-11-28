"""Windows desktop entry: one launch at a time, private diagnostics, native errors."""
import contextlib
import ctypes
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re

from scripts.start_workbench import start_workbench


REASONS = {
    'WORKBENCH_PORT_OCCUPIED': '8899 端口被其他服务占用，或现有服务无法确认身份。请先检查占用情况。',
    'WORKBENCH_START_FAILED': '工作台后台服务启动失败，请查看服务日志。',
    'SHARED_BROWSER_CONFIG_MISSING': '缺少公共浏览器位置配置，请按 README 配置 browser-launcher.local.json。',
    'SHARED_BROWSER_CONFIG_INVALID': '公共浏览器位置配置格式有误，请检查 browser-launcher.local.json。',
    'SHARED_BROWSER_NOT_FOUND': '找不到公共浏览器工具，请检查配置中的工具目录。',
    'SHARED_BROWSER_VERSION_MISMATCH': '公共浏览器工具版本不兼容，请检查已安装版本。',
    'WORKBENCH_LAUNCH_CONFIG_ERROR': '工作台或浏览器启动配置有误，请检查本机配置。',
    'BACKEND_PYTHON_NOT_FOUND': '找不到同一环境的 python.exe，请修复 Python 环境并重新安装桌面快捷方式。',
    'EDGE_NOT_INSTALLED': '找不到 Microsoft Edge，请检查本机浏览器安装。',
    'EDGE_ENDPOINT_UNAVAILABLE': '专用 Edge 已尝试启动，但未能确认连接。请查看日志后重试。',
    'BROWSER_START_BUSY': '专用浏览器正在启动，请稍后再次打开。',
    'WORKBENCH_DESKTOP_LOG_FAILED': '无法创建桌面启动日志，请检查项目目录权限和磁盘空间。',
    'WORKBENCH_DESKTOP_FAILED': '桌面启动发生异常，请检查本机配置，或使用命令行入口诊断。',
}


@contextlib.contextmanager
def launch_guard(root):
    """A session-local mutex is released by Windows even after a launcher crash."""
    from ctypes import wintypes

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.ReleaseMutex.argtypes = [wintypes.HANDLE]
    kernel.ReleaseMutex.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    identity = hashlib.sha256(os.path.normcase(str(root.resolve())).encode('utf-8')).hexdigest()
    handle = kernel.CreateMutexW(None, True, 'Local\\DailyWorkbench.Desktop.' + identity)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    acquired = ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS
    try:
        yield acquired
    finally:
        if acquired:
            kernel.ReleaseMutex(handle)
        kernel.CloseHandle(handle)


def show_error(message):
    """Display an error without a console, GUI toolkit, or additional dependency."""
    from ctypes import wintypes

    user = ctypes.WinDLL('user32', use_last_error=True)
    user.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
    user.MessageBoxW.restype = ctypes.c_int
    user.MessageBoxW(None, message, '每日工作台 · 启动失败', 0x10 | 0x10000)


def safe_result(result):
    """Only diagnostic status fields may reach disk; never log arbitrary results."""
    status = result.get('status')
    code = result.get('code', '')
    if not isinstance(code, str) or not re.fullmatch(r'[A-Z0-9_]{0,80}', code):
        code = 'WORKBENCH_DESKTOP_FAILED'
    return {
        'time': datetime.now().astimezone().isoformat(timespec='seconds'),
        'status': status if status in ('ready', 'blocked', 'failed') else 'failed',
        'code': code,
        'server_started': result.get('server_started') is True,
    }


def error_message(code, root, log_path):
    reason = REASONS.get(code, '专用浏览器启动或窗口复用失败，请查看错误码并使用命令行入口诊断。')
    logs = [p for p in (log_path, root / '.private/browser/server.log') if p.is_file()]
    log_hint = '\n'.join('日志：' + str(p) for p in logs) if logs else '日志未能写入，请检查项目目录权限。'
    return f'{reason}\n\n错误码：{code}\n{log_hint}\n\n诊断入口：scripts/start_workbench.cmd --check-only'


def run_desktop(root):
    """Start the workbench quietly; busy clicks are harmless and failures visible."""
    root = Path(root).resolve()
    log_path = root / '.private/browser/desktop-launcher.log'
    code = 'WORKBENCH_DESKTOP_FAILED'
    try:
        with launch_guard(root) as acquired:
            if not acquired:
                return 0
            try:
                log_path.parent.mkdir(parents=True, exist_ok=True)
                output = log_path.open('a', encoding='utf-8')
            except OSError:
                code = 'WORKBENCH_DESKTOP_LOG_FAILED'
                raise
            with output:
                try:
                    # Third-party diagnostics must not spill page content or secrets to disk.
                    with open(os.devnull, 'w', encoding='utf-8') as sink, \
                            contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                        result = safe_result(start_workbench(root))
                except Exception:
                    result = safe_result({'status': 'failed', 'code': code})
                output.write(json.dumps(result, ensure_ascii=True) + '\n')
                output.flush()
            if result['status'] == 'ready':
                return 0
            code = result['code'] or 'WORKBENCH_DESKTOP_FAILED'
            show_error(error_message(code, root, log_path))
            return 2
    except Exception:
        # No exception text: configuration values or third-party errors may be private.
        show_error(error_message(code, root, log_path))
        return 2
