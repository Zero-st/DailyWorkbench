"""Desktop startup behavior; operating system boundaries are isolated."""
import contextlib
import os
import sys
from unittest.mock import patch

import pytest

from scripts import desktop_launcher as desktop


def test_failed_start_shows_chinese_reason_and_records_only_safe_fields(tmp_path):
    result = {'status': 'blocked', 'code': 'WORKBENCH_PORT_OCCUPIED',
              'browser_content': 'private-page-secret'}
    with patch.object(desktop, 'launch_guard', return_value=contextlib.nullcontext(True)), \
            patch.object(desktop, 'start_workbench', return_value=result), \
            patch.object(desktop, 'show_error') as notify:
        assert desktop.run_desktop(tmp_path) == 2
    message = notify.call_args.args[0]
    assert '8899' in message and '占用' in message
    assert 'WORKBENCH_PORT_OCCUPIED' in message
    assert 'desktop-launcher.log' in message
    log = (tmp_path / '.private/browser/desktop-launcher.log').read_text('utf-8')
    assert 'WORKBENCH_PORT_OCCUPIED' in log
    assert 'private-page-secret' not in log


def test_duplicate_click_does_not_start_or_show_an_error(tmp_path):
    with patch.object(desktop, 'launch_guard', return_value=contextlib.nullcontext(False)), \
            patch.object(desktop, 'start_workbench') as start, \
            patch.object(desktop, 'show_error') as notify:
        assert desktop.run_desktop(tmp_path) == 0
    start.assert_not_called()
    notify.assert_not_called()


def test_success_without_console_restores_streams_and_shows_no_dialog(tmp_path):
    with patch.object(desktop, 'launch_guard', return_value=contextlib.nullcontext(True)), \
            patch.object(desktop, 'start_workbench', return_value={'status': 'ready'}), \
            patch.object(desktop, 'show_error') as notify, \
            patch.object(sys, 'stdout', None), patch.object(sys, 'stderr', None):
        assert desktop.run_desktop(tmp_path) == 0
        assert sys.stdout is None and sys.stderr is None
    notify.assert_not_called()


def test_unexpected_exception_does_not_disclose_exception_text(tmp_path):
    with patch.object(desktop, 'launch_guard', return_value=contextlib.nullcontext(True)), \
            patch.object(desktop, 'start_workbench', side_effect=RuntimeError('credential-secret')), \
            patch.object(desktop, 'show_error') as notify:
        assert desktop.run_desktop(tmp_path) == 2
    assert 'WORKBENCH_DESKTOP_FAILED' in notify.call_args.args[0]
    assert 'credential-secret' not in notify.call_args.args[0]
    assert 'credential-secret' not in (tmp_path / '.private/browser/desktop-launcher.log').read_text('utf-8')


@pytest.mark.skipif(os.name != 'nt', reason='Windows desktop mutex')
def test_launch_guard_blocks_a_second_entry_and_releases_after_failure(tmp_path):
    with pytest.raises(RuntimeError):
        with desktop.launch_guard(tmp_path) as first:
            assert first
            with desktop.launch_guard(tmp_path) as second:
                assert not second
            raise RuntimeError('simulated startup failure')
    with desktop.launch_guard(tmp_path) as after_failure:
        assert after_failure
