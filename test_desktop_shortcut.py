"""Desktop shortcut installation uses temporary folders, never the real desktop."""
import os
from pathlib import Path
import sys
from unittest.mock import Mock, patch

import pytest

from scripts import install_desktop_shortcut as installer


def test_wb_python_selects_the_environment_and_requires_pythonw(tmp_path, monkeypatch):
    console = tmp_path / 'Python with spaces/python.exe'
    console.parent.mkdir()
    console.touch()
    windowed = console.with_name('pythonw.exe')
    monkeypatch.setenv('WB_PYTHON', str(console))
    with patch.object(installer.subprocess, 'run', return_value=Mock(returncode=0, stdout=str(console))):
        with pytest.raises(installer.InstallError, match='pythonw.exe'):
            installer.resolve_python()
        windowed.touch()
        assert installer.resolve_python() == windowed


@pytest.mark.skipif(os.name != 'nt', reason='Windows Shell shortcuts')
def test_shortcut_handles_spaces_and_chinese_and_can_be_reinstalled(tmp_path, monkeypatch):
    monkeypatch.delenv('WB_PYTHON', raising=False)
    root = tmp_path / '工作台 with spaces'
    (root / 'scripts').mkdir(parents=True)
    (root / 'icons').mkdir()
    (root / 'scripts/start_workbench.pyw').touch()
    source = Path(__file__).resolve().parent / 'icons/icon-192.png'
    (root / 'icons/icon-192.png').write_bytes(source.read_bytes())
    desktop_dir = tmp_path / '测试 桌面'
    desktop_dir.mkdir()
    first = installer.install_shortcut(root, desktop_dir)
    second = installer.install_shortcut(root, desktop_dir)
    assert first['status'] == 'created' and second['status'] == 'updated'
    assert Path(first['path']).is_file()
    assert Path(first['target']) == Path(sys.executable).with_name('pythonw.exe')
    assert str(root / 'scripts/start_workbench.pyw') in first['arguments']
    assert first['working_directory'] == str(root)
    icon = root / '.private/browser/workbench.ico'
    assert icon.read_bytes()[:6] == b'\x00\x00\x01\x00\x01\x00'
    assert str(icon) in first['icon']
    assert len(list(desktop_dir.glob('*.lnk'))) == 1


@pytest.mark.skipif(os.name != 'nt', reason='Windows Shell shortcuts')
def test_unrelated_same_name_shortcut_is_preserved(tmp_path, monkeypatch):
    monkeypatch.delenv('WB_PYTHON', raising=False)
    root = Path(__file__).resolve().parent
    shortcut = tmp_path / '每日工作台.lnk'
    shortcut.write_bytes(b'unrelated shortcut - preserve these bytes')
    with pytest.raises(installer.InstallError, match='同名'):
        installer.install_shortcut(root, tmp_path)
    assert shortcut.read_bytes() == b'unrelated shortcut - preserve these bytes'
