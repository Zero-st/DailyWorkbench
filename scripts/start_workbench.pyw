"""No-console Windows entry for the existing workbench launcher."""
import ctypes
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
try:
    sys.path.insert(0, str(ROOT))
    from scripts.desktop_launcher import run_desktop
except Exception:
    ctypes.windll.user32.MessageBoxW(
        None, '桌面启动入口文件缺失或损坏，请检查项目目录并重新安装快捷方式。',
        '每日工作台 · 启动失败', 0x10 | 0x10000)
    raise SystemExit(2)

if __name__ == '__main__':
    raise SystemExit(run_desktop(ROOT))
