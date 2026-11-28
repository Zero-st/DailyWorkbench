"""Install this checkout's no-console Windows desktop shortcut (standard library)."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys


MARKER = 'DailyWorkbench desktop launcher v1'
SHELL_SCRIPT = r'''
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$data = [Console]::In.ReadToEnd() | ConvertFrom-Json
$desktop = $data.desktop
if (-not $desktop) { $desktop = [Environment]::GetFolderPath('Desktop') }
if (-not $desktop -or -not (Test-Path -LiteralPath $desktop -PathType Container)) {
  @{status='error'; code='DESKTOP_MISSING'} | ConvertTo-Json -Compress
  exit 2
}
$path = Join-Path $desktop ($data.name + '.lnk')
$shell = New-Object -ComObject WScript.Shell
$exists = Test-Path -LiteralPath $path
if ($exists) {
  try { $existing = $shell.CreateShortcut($path); $owned = $existing.Description -eq $data.marker }
  catch { $owned = $false }
  if (-not $owned) {
    @{status='error'; code='SHORTCUT_NAME_CONFLICT'} | ConvertTo-Json -Compress
    exit 2
  }
}
try {
  $shortcut = $shell.CreateShortcut($path)
  $shortcut.TargetPath = $data.pythonw
  $shortcut.Arguments = $data.arguments
  $shortcut.WorkingDirectory = $data.root
  $shortcut.Description = $data.marker
  $shortcut.IconLocation = $data.icon + ',0'
  $shortcut.Save()
  $saved = $shell.CreateShortcut($path)
  $status = if ($exists) { 'updated' } else { 'created' }
  @{status=$status; path=$path; target=$saved.TargetPath; arguments=$saved.Arguments;
    working_directory=$saved.WorkingDirectory; icon=$saved.IconLocation} | ConvertTo-Json -Compress
} catch {
  @{status='error'; code='SHORTCUT_SAVE_FAILED'} | ConvertTo-Json -Compress
  exit 2
}
'''


class InstallError(Exception):
    pass


def resolve_python():
    """Resolve the configured console interpreter before pinning its GUI sibling."""
    candidate = os.environ.get('WB_PYTHON') or sys.executable
    candidate = shutil.which(candidate) or candidate
    try:
        result = subprocess.run(
            [candidate, '-X', 'utf8', '-c', 'import sys; print(sys.executable)'],
            capture_output=True, text=True, encoding='utf-8', timeout=10,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
    except (OSError, subprocess.SubprocessError):
        raise InstallError('无法运行 Python，请检查 WB_PYTHON 或当前解释器。') from None
    if result.returncode or not result.stdout.strip():
        raise InstallError('无法确认 Python 位置，请将 WB_PYTHON 指向可用的 python.exe。')
    console = Path(result.stdout.strip())
    windowed = console.with_name('pythonw.exe')
    if not console.is_absolute() or not console.is_file() or not windowed.is_file():
        raise InstallError('当前 Python 环境缺少 python.exe 或 pythonw.exe，请修复后重试。')
    return windowed


def write_icon(source, destination):
    """ICO supports embedded PNG: preserve the existing 192px artwork verbatim."""
    png = source.read_bytes()
    if png[:8] != b'\x89PNG\r\n\x1a\n' or len(png) < 24:
        raise InstallError('工作台图标不是有效的 PNG 文件。')
    width, height = struct.unpack('>II', png[16:24])
    if not (1 <= width <= 256 and 1 <= height <= 256):
        raise InstallError('桌面图标需要不超过 256 像素的 PNG 文件。')
    header = struct.pack('<HHH', 0, 1, 1)
    entry = struct.pack('<BBBBHHII', width % 256, height % 256, 0, 0, 1, 32, len(png), 22)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(header + entry + png)


def install_shortcut(root, desktop_dir=None):
    """Create/update only owned shortcuts; an explicit folder supports isolated tests."""
    if os.name != 'nt':
        raise InstallError('桌面快捷方式安装器仅支持 Windows。')
    root = Path(root).resolve()
    entry = root / 'scripts/start_workbench.pyw'
    if not entry.is_file():
        raise InstallError('找不到 scripts/start_workbench.pyw，请确认项目目录完整。')
    windowed = resolve_python()
    icon = root / '.private/browser/workbench.ico'
    write_icon(root / 'icons/icon-192.png', icon)
    payload = {
        'desktop': str(Path(desktop_dir).resolve()) if desktop_dir is not None else '',
        'name': '每日工作台', 'marker': MARKER, 'root': str(root),
        'pythonw': str(windowed), 'arguments': subprocess.list2cmdline(['-X', 'utf8', str(entry)]),
        'icon': str(icon),
    }
    try:
        result = subprocess.run(
            ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', SHELL_SCRIPT],
            input=json.dumps(payload, ensure_ascii=True), capture_output=True,
            text=True, encoding='utf-8', timeout=20,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        reply = json.loads(result.stdout.lstrip('\ufeff'))
    except (OSError, ValueError, subprocess.SubprocessError):
        raise InstallError('无法调用 Windows 快捷方式接口，请检查 PowerShell 和当前用户权限。') from None
    if result.returncode or reply.get('status') not in ('created', 'updated'):
        messages = {
            'SHORTCUT_NAME_CONFLICT': '桌面已有同名“每日工作台”文件，已保留；请先手动改名后重试。',
            'DESKTOP_MISSING': '找不到当前用户的桌面目录，请检查 Windows 桌面位置。',
            'SHORTCUT_SAVE_FAILED': '无法保存桌面快捷方式，请检查目录权限。',
        }
        raise InstallError(messages.get(reply.get('code'), '桌面快捷方式安装失败。'))
    return reply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--desktop-dir', type=Path, help='Override desktop folder for an isolated installation')
    args = parser.parse_args()
    try:
        result = install_shortcut(Path(__file__).resolve().parents[1], args.desktop_dir)
    except (InstallError, OSError) as exc:
        print(f'安装失败：{exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
