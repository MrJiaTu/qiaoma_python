"""从真实终端按键验证原答案、磁盘冲突和复习副本保护。"""

from datetime import date, timedelta
from pathlib import Path

import pytest

from qiaoma.app import QiaomaApp
from qiaoma.core.plan import set_goals
from qiaoma.core.state import State
from qiaoma.core.workspace import init_workspace, packaged_curriculum
from qiaoma.screens.reset import ResetModal


def first_file(workspace):
    return workspace / "exercises/variables/variables01.py"


@pytest.mark.parametrize("action", ["quit", "switch", "backup", "reset"])
async def test_last_keystroke_is_saved_before_the_change_message(workspace, action):
    """同一轮事件里粘贴后退出或切题，TextArea.Changed 可能还在队列里。"""
    path = first_file(workspace)
    original = path.read_bytes()
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        screen.editor.insert("#")
        assert screen.editor.text.startswith("#change")
        if action == "quit":
            await app.action_quit()
        elif action == "switch":
            screen.load_exercise("strings01")
            await pilot.pause()
            assert screen.exercise_id == "strings01"
            assert not screen._dirty and screen._debounce_timer is None
        elif action == "backup":
            assert screen._save_for_backup()
            await pilot.pause()
            assert not screen._dirty and screen._debounce_timer is None
        else:
            screen._confirm_reset(True)
            await pilot.pause()
            assert not screen._dirty and screen._debounce_timer is None
    if action == "reset":
        assert b"#" + original in [
            draft.read_bytes() for draft in (workspace / "drafts").glob("*.py")
        ]
    else:
        assert path.read_bytes() == b"#" + original
    assert State.load(workspace).stats(app.manifest).attempts == 0


async def test_result_queued_immediately_before_edit_does_not_count(workspace):
    from qiaoma.core.runner import CheckResult

    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        screen.editor.insert("x")
        screen._apply_result(screen._revision, CheckResult("passed", "旧结果"))
        await pilot.pause()
        assert not State.load(workspace).completed
        assert screen._next_id is None and screen.editor.text.startswith("xchange")


@pytest.mark.parametrize("cancel", ["enter", "escape"])
async def test_reset_requires_confirmation(workspace, cancel):
    path = first_file(workspace)
    original = path.read_bytes()
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        await pilot.press("x", "f2")
        assert isinstance(app.screen, ResetModal)
        await pilot.press(cancel)
        assert app.screen is screen and screen.editor.text.startswith("xchange")
        assert path.read_bytes() == original
        await pilot.press("f2", "y")
        assert app.screen is screen and "我还没做完" in screen.editor.text
        assert path.read_bytes() == first_file(packaged_curriculum()).read_bytes()
        drafts = [
            p.read_bytes() for p in (workspace / "drafts").glob("variables01-*.py")
        ]
        assert set(drafts) == {original, b"x" + original}
        assert State.load(workspace).stats(app.manifest).attempts == 0


async def test_reset_rechecks_disk_after_confirmation(workspace):
    path = first_file(workspace)
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        await pilot.press("f6", "f7", "enter", "f2")
        assert isinstance(app.screen, ResetModal)
        path.write_text("change = 65 # external", encoding="utf-8")
        await pilot.press("y")
        assert app.screen.editor.text == "change = 65 # external"
        assert path.read_text(encoding="utf-8") == app.screen.editor.text
        assert not (workspace / "drafts").exists()


@pytest.mark.parametrize(
    "keys",
    [("ctrl+s",), ("ctrl+q",), ("escape",), ("f4", "down", "enter", "enter")],
)
@pytest.mark.parametrize("newline", [b"\n", b"\r\n"], ids=["lf", "crlf"])
async def test_conflict_keeps_both_answers_and_stops_action(
    workspace, keys, newline, wait_for_editor
):
    path = first_file(workspace)
    path.write_bytes(b"change = 100 - 35" + newline)
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        await pilot.press("x")
        draft = screen.editor.text
        path.write_bytes(b"change = 65 # external")
        await pilot.press(*keys)
        if "f4" in keys:
            await wait_for_editor(pilot)
        assert app.is_running and app.screen is screen
        assert screen.exercise_id == "variables01"
        assert path.read_bytes() == b"change = 65 # external"
        assert screen.editor.text == "change = 65 # external"
        (backup,) = (workspace / "drafts").glob("variables01-*.py")
        # 文本模式读取会将 CRLF 转换为 LF，直接核对草稿的原始字节。
        assert (
            backup.read_bytes()
            == draft.encode("utf-8")
            == b"xchange = 100 - 35" + newline
        )
        assert backup.name in str(screen.result_panel.render())
        assert State.load(workspace).stats(app.manifest).attempts == 0
        await pilot.press("ctrl+q")
    assert list((workspace / "drafts").iterdir()) == [backup]


async def test_clean_buffer_shows_externally_edited_answer_before_check(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        first_file(workspace).write_bytes(b"change = 65 # external")
        await pilot.press("ctrl+s")
        await app.workers.wait_for_complete()
        assert app.screen.editor.text == "change = 65 # external"
        assert app.state.is_done("variables01")
        assert not (workspace / "drafts").exists()


async def test_failed_replace_keeps_editor_and_disk(workspace, monkeypatch):
    path = first_file(workspace)
    original = path.read_bytes()
    replace = Path.replace

    def fail_write(self, target):
        if target == path:
            raise PermissionError("file in use")
        return replace(self, target)

    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        with monkeypatch.context() as patch:
            patch.setattr(Path, "replace", fail_write)
            await pilot.press("x", "ctrl+s", "ctrl+q")
            assert app.is_running and app.screen is screen
            assert screen.editor.text.startswith("xchange")
            assert "file in use" in str(screen.result_panel.render())
            assert State.load(workspace).stats(app.manifest).attempts == 0
            assert path.read_bytes() == original
            assert len(list(path.parent.iterdir())) == 2
        await pilot.press("ctrl+q")
    assert path.read_bytes().startswith(b"xchange")


async def test_same_due_copy_survives_plan_and_review_switches(tmp_path):
    workspace = init_workspace(tmp_path / "练习")
    original = first_file(workspace).read_bytes()
    state = State.load(workspace)
    state.record_result("variables01", "passed", today=date.today() - timedelta(days=1))
    set_goals(state, new=0, review=1, challenge=0)
    app = QiaomaApp(workspace, review_source="due")
    async with app.run_test() as pilot:
        screen = app.screen
        initial = screen.editor.text
        await pilot.press("x")
        draft, cursor = screen.editor.text, screen.editor.cursor_location
        for keys in (("ctrl+g", "enter"), ("f7", "d", "enter"), ("f7", "d", "enter")):
            await pilot.press(*keys)
            assert screen.editor.text == draft
            assert screen.editor.cursor_location == cursor
        await pilot.press("f2")
        assert app.screen is screen and screen.editor.text == initial
        assert first_file(workspace).read_bytes() == original


@pytest.mark.parametrize("missing", [True, False])
async def test_missing_or_readonly_file_keeps_draft_until_repaired(
    workspace, missing, wait_for_editor
):
    path = first_file(workspace)
    original = path.read_bytes()
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        if missing:
            path.unlink()
        else:
            path.chmod(0o444)
        try:
            await pilot.press("x", "ctrl+s", "f4", "down", "enter", "enter")
            await wait_for_editor(pilot)
            assert app.screen is screen and screen.exercise_id == "variables01"
            assert screen.editor.text.startswith("xchange")
            assert State.load(workspace).stats(app.manifest).attempts == 0
            if missing:
                assert not path.exists()
            else:
                assert path.read_bytes() == original
        finally:
            if missing:
                path.write_bytes(original)
            else:
                path.chmod(0o644)
        await pilot.press("ctrl+q")
    assert path.read_bytes().startswith(b"xchange")


async def test_file_changed_while_checking_does_not_advance(workspace, monkeypatch):
    from qiaoma.screens import exercise

    path = first_file(workspace)

    def changed_during_check(*args):
        path.write_bytes(b"change = 10 # external")
        return exercise.CheckResult("passed", "全部检查通过")

    monkeypatch.setattr(exercise, "run_check", changed_during_check)
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+s")
        await app.workers.wait_for_complete()
        assert app.screen.editor.text == "change = 10 # external"
        assert app.screen._next_id is None
        assert not State.load(workspace).completed


async def test_editing_a_bom_file_preserves_its_encoding_and_line_endings(workspace):
    from codecs import BOM_UTF8

    path = first_file(workspace)
    original = b"change = 100 - 35\r\n"
    path.write_bytes(BOM_UTF8 + original)
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        await pilot.press("#", "ctrl+q")
    assert path.read_bytes() == BOM_UTF8 + b"#" + original


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
async def test_chinese_paste_survives_resize_and_restart(workspace, newline):
    from codecs import BOM_UTF8

    from textual.events import Paste

    path = first_file(workspace)
    original = "change = 100 - 35" + newline
    path.write_bytes(BOM_UTF8 + original.encode())
    pasted = "# 饭卡余额（元）\n午饭 = '牛肉面'\n"
    expected = pasted.replace("\n", newline) + original

    async with QiaomaApp(workspace).run_test(size=(40, 16)) as pilot:
        screen = pilot.app.screen
        # 终端先把粘贴事件交给应用，由它转发到焦点控件。
        pilot.app.post_message(Paste(pasted))
        await pilot.pause()
        await pilot.resize_terminal(80, 24)
        assert screen.editor.text == expected
        await pilot.press("escape")
    assert path.read_bytes() == BOM_UTF8 + expected.encode()
    async with QiaomaApp(workspace).run_test(size=(32, 16)) as pilot:
        assert pilot.app.screen.editor.text == expected
        assert pilot.app.screen.editor.has_focus
        assert not pilot.app.screen._dirty
    assert State.load(workspace).attempts_on(date.today()) == 0


async def test_file_changed_while_waiting_for_state_lock_is_not_credited(
    workspace, monkeypatch
):
    from contextlib import contextmanager

    from qiaoma.core import state

    lock = state.workspace_lock
    path = first_file(workspace)

    @contextmanager
    def late_edit(root):
        with lock(root):
            path.write_bytes(b"# saved from another window")
            yield

    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        monkeypatch.setattr(state, "workspace_lock", late_edit)
        await pilot.press("ctrl+s")
        await app.workers.wait_for_complete()
        assert app.screen.editor.text == "# saved from another window"
        assert not State.load(workspace).completed
        assert app.screen._next_id is None
