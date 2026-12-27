"""不同命令或窗口写入同一学习目录时，使用同一份最新记录。"""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from threading import Barrier

import pytest

from qiaoma.core.plan import set_goals
from qiaoma.core.state import State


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
