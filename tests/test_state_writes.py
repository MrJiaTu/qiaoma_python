"""不同命令或窗口写入同一学习目录时，使用同一份最新记录。"""

import errno
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from threading import Barrier

import pytest

from qiaoma.core.plan import set_goals
from qiaoma.core.state import PREVIOUS_STATE, State, StateReadError


@pytest.fixture
def busy_lock(monkeypatch):
    """模拟另一个窗口打包大目录，无需在每个平台真的等几十秒。"""
    from qiaoma.core import locking

    delays = []
    monkeypatch.setattr(locking, "sleep", delays.append)
    monkeypatch.setattr(locking, "monotonic", lambda: sum(delays))

    def install(callback):
        if os.name == "nt":
            monkeypatch.setattr(locking.msvcrt, "locking", callback)
        else:
            monkeypatch.setattr(locking.fcntl, "flock", callback)

    return delays, install


@pytest.mark.parametrize("busy", [errno.EACCES, errno.EAGAIN])
def test_progress_retries_a_busy_lock(workspace, busy_lock, busy):
    delays, install = busy_lock

    def busy_then_free(*args):
        if len(delays) < 12:
            raise OSError(busy, "busy")

    install(busy_then_free)
    with State.load(workspace).edit() as current:
        current.mark_done("variables01")
    assert len(delays) == 12 and 0 < max(delays) < 1
    assert State.load(workspace).completed == {"variables01"}


def test_progress_lock_deadline_and_unrelated_io_error(workspace, busy_lock):
    delays, install = busy_lock
    path = workspace / "state.json"
    before = b'{"completed":["variables01"]}'
    path.write_bytes(before)
    code = errno.EACCES

    def unavailable(*args):
        raise OSError(code, "busy")

    install(unavailable)
    with pytest.raises(TimeoutError, match="学习目录.*重试"):
        with State.load(workspace).edit():
            pytest.fail("不能无锁写入")
    assert 10 < sum(delays) <= 60
    code = errno.EIO
    delays.clear()
    with pytest.raises(OSError) as error:
        with State.load(workspace).edit():
            pytest.fail("设备错误应直接上报")
    assert error.value.errno == code and not delays
    assert path.read_bytes() == before
    assert not (workspace / PREVIOUS_STATE).exists()


def test_two_snapshots_keep_both_actions(workspace):
    editor, cli = State.load(workspace), State.load(workspace)
    with editor.edit() as current:
        current.record_help("variables01", 1)
        current.toggle_favorite("strings01")
    with cli.edit() as current:
        assert current.help_used("variables01")
        current.record_result("variables01", "passed")
    assert State.load(workspace).independent("variables01") is False
    set_goals(editor, new=2)
    reloaded = State.load(workspace)
    assert reloaded.favorites == {"strings01"}
    assert reloaded.is_done("variables01") and reloaded.daily_goals["new"] == 2
    assert editor.is_done("variables01")


def test_concurrent_attempts_are_all_counted(workspace):
    ready = Barrier(3)
    day = date(2026, 1, 1)

    def solve(exercise):
        session = State.load(workspace)
        ready.wait(timeout=20)
        for _ in range(3):
            with session.edit() as current:
                current.record_result(exercise, "passed", today=day)

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(solve, ("variables01", "variables02", "strings01")))

    saved = State.load(workspace)
    assert saved.attempts_on(day) == 9
    assert saved.completed == {"variables01", "variables02", "strings01"}


def test_failed_commit_does_not_leak_into_later_saves(workspace, monkeypatch):
    state = State.load(workspace)
    state.mark_done("strings01")
    state.save()

    def fail_write(self, target):
        raise PermissionError("无法保存")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", fail_write)
        with pytest.raises(PermissionError), state.edit() as current:
            current.record_result("variables01", "passed")
    assert not state.is_done("variables01")
    with state.edit() as current:
        current.toggle_favorite("strings01")
    assert State.load(workspace).completed == {"strings01"}


def test_stale_direct_save_does_not_replace_newer_progress(workspace):
    stale = State.load(workspace)
    with State.load(workspace).edit() as current:
        current.record_result("variables01", "passed")
    with pytest.raises(ValueError, match="其他窗口"):
        stale.save()
    assert State.load(workspace).completed == {"variables01"}


@pytest.mark.parametrize("existing", [False, True])
def test_external_save_while_flushing_progress_is_not_overwritten(
    workspace, monkeypatch, existing
):
    path = workspace / "state.json"
    if existing:
        path.write_bytes(b'{"completed":["variables01"]}')
    state = State.load(workspace)
    saved = b'{"completed":["strings01"],"updated_elsewhere":true}'
    fsync = os.fsync

    def save_in_another_program(fd):
        fsync(fd)
        path.write_bytes(saved)

    monkeypatch.setattr(os, "fsync", save_in_another_program)
    with pytest.raises(ValueError, match="其他窗口"), state.edit() as editing:
        editing.mark_done("variables02")
    assert path.read_bytes() == saved
    assert "variables02" not in state.completed


def test_missing_live_progress_does_not_start_over(workspace):
    state = State.load(workspace)
    state.mark_done("variables01")
    state.save()
    path = workspace / "state.json"
    path.rename(workspace / "saved.json")
    with pytest.raises(ValueError, match="移走"), state.edit() as current:
        current.toggle_favorite("strings01")
    assert not path.exists() and state.completed == {"variables01"}


@pytest.mark.parametrize("action", ["edit", "save", "refreshed"])
def test_empty_session_cannot_hide_a_later_backup(workspace, action):
    state = State.load(workspace)
    # 另一个窗口做了题，随后同步软件移走了主文件，只剩可恢复的快照。
    previous = workspace / PREVIOUS_STATE
    raw = b'{"completed":["variables01"]}'
    previous.write_bytes(raw)
    with pytest.raises(StateReadError, match="缺少 state.json"):
        if action == "edit":
            with state.edit() as current:
                current.toggle_favorite("strings01")
        else:
            getattr(state, action)()
    assert not (workspace / "state.json").exists()
    assert previous.read_bytes() == raw and not state.favorites


def test_initial_save_rechecks_backup_after_sync(workspace, monkeypatch):
    state = State.load(workspace)
    previous = workspace / PREVIOUS_STATE
    raw = b'{"completed":["variables01"]}'
    sync = os.fsync

    def restored_while_writing(fd):
        sync(fd)
        previous.write_bytes(raw)

    monkeypatch.setattr(os, "fsync", restored_while_writing)
    with (
        pytest.raises(StateReadError, match="缺少 state.json"),
        state.edit() as current,
    ):
        current.mark_done("strings01")
    assert not (workspace / "state.json").exists()
    assert not state.completed and previous.read_bytes() == raw


def test_linked_progress_cannot_replace_the_last_local_backup(workspace, tmp_path):
    other = tmp_path / "other.json"
    other.write_bytes(b'{"completed":["strings01"]}')
    previous = workspace / PREVIOUS_STATE
    previous.write_bytes(b'{"completed":["variables01"]}')
    try:
        (workspace / "state.json").symlink_to(other)
    except OSError:
        pytest.skip("此平台不允许创建符号链接")
    with pytest.raises(StateReadError, match="链接"):
        State.load(workspace)
    assert previous.read_bytes() == b'{"completed":["variables01"]}'
    assert other.read_bytes() == b'{"completed":["strings01"]}'


def test_dangling_lock_link_cannot_create_an_external_file(workspace, tmp_path):
    outside = tmp_path / "external"
    try:
        (workspace / ".qiaoma.lock").symlink_to(outside)
    except OSError:
        pytest.skip("此平台不允许创建符号链接")
    with pytest.raises(OSError, match="链接"):
        State.load(workspace).save()
    assert not outside.exists() and not (workspace / "state.json").exists()


async def test_failed_progress_write_keeps_editor_and_allows_retry(
    workspace, monkeypatch
):
    from qiaoma.app import QiaomaApp

    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        await pilot.press("x")
        draft = screen.editor.text

        def fail_write(self):
            raise PermissionError("进度目录不可写")

        with monkeypatch.context() as patch:
            patch.setattr(State, "_write", fail_write)
            await pilot.press("f6", "f1", "ctrl+r")
            assert app.is_running and app.screen is screen
            assert not app.state.favorites
            assert not app.state.help_used("variables01")
            assert not screen.hint_panel.display
            assert screen.editor.text == draft
        await pilot.press("f6")
        assert State.load(workspace).favorites == {"variables01"}


def test_invalid_progress_doctor_keeps_selected_workspace(workspace, capsys):
    from qiaoma.cli import main

    (workspace / "state.json").write_bytes(b"{")
    with pytest.raises(SystemExit):
        main(["-w", str(workspace), "next"])
    output = capsys.readouterr().out
    assert any(
        " -w " in line and str(workspace) in line and line.endswith(" doctor")
        for line in output.splitlines()
    )
    assert (workspace / "state.json").read_bytes() == b"{"
