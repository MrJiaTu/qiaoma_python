"""通过实际按键验证备份、预览、恢复和取消。"""

import asyncio
import threading
from datetime import date, timedelta
from pathlib import Path
from zipfile import ZipFile

import pytest
from textual.containers import VerticalScroll
from textual.widgets import Input, Static

from qiaoma.app import QiaomaApp
from qiaoma.core.backup import backup_workspace
from qiaoma.core.state import State


async def wait_for_operation(app, pilot):
    await app.workers.wait_for_complete()
    await pilot.pause()
    return str(app.screen.query_one("#archive-message", Static).render())


@pytest.mark.parametrize("size", [(32, 16), (40, 16), (80, 24), (120, 30)])
async def test_create_preview_and_confirm_to_a_new_directory(workspace, tmp_path, size):
    app = QiaomaApp(workspace)
    source = workspace / "exercises/variables/variables01.py"
    saved = tmp_path / "学习 [手写] & 测试.zip"
    target = tmp_path / "学习副本"
    original = source.read_bytes()
    async with app.run_test(size=size) as pilot:
        screen = app.screen
        await pilot.press("#", "ctrl+b")
        field = app.screen.query_one(Input)
        assert field.has_focus and app.screen is not screen
        assert app.screen.query_one(VerticalScroll).max_scroll_y == 0
        assert source.read_bytes() == original
        field.value = str(saved)
        await pilot.press("enter")
        assert "已备份" in await wait_for_operation(app, pilot)
        with ZipFile(saved) as archive:
            assert (
                archive.read(source.relative_to(workspace).as_posix())
                == b"#" + original
            )
        await pilot.press("f3", "enter")
        assert "校验通过" in await wait_for_operation(app, pilot)
        assert app.screen.query_one(VerticalScroll).max_scroll_y == 0
        field.value = str(target)
        await pilot.press("enter")
        assert not target.exists()
        await pilot.press("f6")
        assert "已恢复" in await wait_for_operation(app, pilot)
        copy = target / source.relative_to(workspace)
        assert copy.read_bytes() == source.read_bytes() == b"#" + original
        assert State.load(target).stats(app.manifest).attempts == 0
        await pilot.press("escape")
        assert app.screen is screen and screen.editor.has_focus
        assert app.workspace == workspace and not app.state.completed
        assert "已保存" in str(screen.result_panel.border_title)
        assert "未运行" in str(screen.result_panel.render())
        assert screen._debounce_timer is None


async def test_cancel_invalid_zip_and_existing_target_are_safe(workspace, tmp_path):
    app = QiaomaApp(workspace)
    saved = tmp_path / "1.zip"
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"bad")
    backup_workspace(workspace, saved)
    async with app.run_test() as pilot:
        screen = app.screen
        await pilot.press("x", "ctrl+b")
        output = Path(app.screen.query_one(Input).value)
        assert output.suffix == ".zip" and output.parent == workspace.parent
        await pilot.press("escape")
        assert not output.exists() and screen.editor.text.startswith("x")
        await pilot.press("ctrl+b", "f3")
        field = app.screen.query_one(Input)
        field.value = str(bad)
        await pilot.press("enter")
        assert "损坏" in await wait_for_operation(app, pilot)
        field.value = f'"{saved}"'
        await pilot.press("enter")
        assert "校验通过" in await wait_for_operation(app, pilot)
        field.value = str(workspace)
        await pilot.press("f6")
        assert "已存在" in await wait_for_operation(app, pilot)
        await pilot.press("escape")
        assert app.screen is screen and screen.editor.text.startswith("x")
        assert not output.exists()


async def test_backup_never_exports_or_discards_a_review_copy(workspace, tmp_path):
    with State.load(workspace).edit() as state:
        state.record_result(
            "variables01", "passed", today=date.today() - timedelta(days=1)
        )
    app = QiaomaApp(workspace, review_source="due")
    key = "exercises/variables/variables01.py"
    before = (workspace / key).read_bytes()
    output = tmp_path / "备份.zip"
    async with app.run_test() as pilot:
        screen = app.screen
        await pilot.press("x", "ctrl+b")
        assert "副本" in str(app.screen.query_one("#archive-message", Static).render())
        app.screen.query_one(Input).value = str(output)
        await pilot.press("enter")
        assert "已备份" in await wait_for_operation(app, pilot)
        await pilot.press("escape")
        assert app.screen is screen and screen.editor.text.startswith("x")
        with ZipFile(output) as archive:
            assert archive.read(key) == (workspace / key).read_bytes() == before
        assert State.load(workspace).attempts_on(date.today()) == 0


async def test_backup_aborts_on_disk_conflict_and_keeps_both_answers(
    workspace, tmp_path
):
    app = QiaomaApp(workspace)
    source = workspace / "exercises/variables/variables01.py"
    async with app.run_test() as pilot:
        screen = app.screen
        await pilot.press("x", "ctrl+b")
        output = tmp_path / "conflict.zip"
        app.screen.query_one(Input).value = str(output)
        source.write_bytes(b"# external")
        await pilot.press("enter")
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert app.screen is screen and screen.editor.text == "# external"
        assert not output.exists() and source.read_bytes() == b"# external"
        (draft,) = (workspace / "drafts").glob("variables01-*.py")
        assert draft.read_bytes().startswith(b"x")


async def test_quit_or_repeated_keys_during_backup_wait_for_completion(
    workspace, tmp_path, monkeypatch
):
    from qiaoma.screens import backup

    entered, finish = threading.Event(), threading.Event()
    calls = []

    def slow_backup(root, path):
        calls.append(path)
        entered.set()
        assert finish.wait(15)
        return backup_workspace(root, path)

    monkeypatch.setattr(backup, "backup_workspace", slow_backup)
    output = tmp_path / "only-once.zip"
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+b")
        modal = app.screen
        modal.query_one(Input).value = str(output)
        try:
            await pilot.press("enter")
            assert await asyncio.to_thread(entered.wait, 5)
            await pilot.press("enter", "f3", "f6", "escape", "ctrl+q")
            assert app.is_running and app.screen is modal and modal.busy
        finally:
            finish.set()
        assert "已备份" in await wait_for_operation(app, pilot)
        assert calls == [output]
        with ZipFile(output) as archive:
            assert archive.testzip() is None
        await pilot.press("escape")
        assert app.screen is not modal
