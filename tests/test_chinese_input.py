"""模拟终端已经提交的字符，候选词本身由系统输入法处理。"""

from __future__ import annotations

from datetime import date

import pytest
from rich.cells import cell_len
from textual import events
from textual.widgets import Input

from qiaoma.app import QiaomaApp
from qiaoma.screens.keys import KeysModal


def commit(widget, text):
    for char in text:
        name = "ideographic_space" if char == "\u3000" else char
        widget.post_message(events.Key(name, char))


@pytest.mark.parametrize("paste", [False, True])
async def test_chinese_commit_and_paste_preserve_source(workspace, paste):
    app = QiaomaApp(workspace)
    sample = "甲　乙，饭卡𠀀"
    path = app.manifest.exercises[0].path(workspace)
    path.write_bytes(b'\xef\xbb\xbfmsg = "replace"\r\n')
    async with app.run_test() as pilot:
        editor = app.screen.editor
        editor.move_cursor((0, 7))
        editor.move_cursor((0, 14), select=True)
        if paste:
            app.post_message(events.Paste(sample))
        else:
            commit(editor, sample)
        await pilot.pause()
        assert editor.text == f'msg = "{sample}"\r\n'
        assert editor.cursor_location == (0, 7 + len(sample))
        assert app.cursor_position.x == (
            editor.content_region.x + editor.gutter_width + 7 + cell_len(sample)
        )
        await pilot.press("ctrl+q")
    assert path.read_bytes() == f'msg = "{sample}"\r\n'.encode("utf-8-sig")
    assert not app.state.attempts_on(date.today())


async def test_editor_candidate_anchor_tracks_soft_wrap_and_resize(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        editor = app.screen.editor
        original = "# 开头" + "中文试写AB" * 12
        editor.load_text(original)
        editor.move_cursor((0, 34))
        for size in [(32, 16), (120, 30), (40, 16), (80, 24)]:
            await pilot.resize_terminal(*size)
            await pilot.pause()
            assert editor.has_focus and editor.cursor_location == (0, 34)
            assert app.cursor_position == editor.cursor_screen_offset
            assert app.cursor_position in editor.content_region
            assert editor.text == original


async def test_archive_path_accepts_chinese_and_restores_editor_anchor(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test(size=(40, 16)) as pilot:
        editor = app.screen.editor
        editor.move_cursor((0, 2))
        await pilot.press("ctrl+b", "f3")
        field = app.screen.query_one(Input)
        assert field.has_focus
        commit(field, "备份　甲.zip")
        await pilot.pause()
        assert field.value == "备份　甲.zip"
        assert app.cursor_position in field.content_region
        assert app.cursor_position.x == field.content_region.x + cell_len(field.value)
        await pilot.press("escape")
        await pilot.pause()
        assert editor.has_focus
        assert app.cursor_position == editor.cursor_screen_offset


async def test_help_without_terminal_fullscreen_key(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test(size=(32, 16)) as pilot:
        editor = app.screen.editor
        before = editor.text
        await pilot.press("ctrl+o")
        assert isinstance(app.screen, KeysModal)
        await pilot.press("ctrl+o")
        assert app.screen.editor is editor and editor.has_focus
        assert editor.text == before
        assert not app.state.attempts_on(date.today())


@pytest.mark.parametrize("answer", ["新　词𠀀", "", None])
async def test_native_entry_undo_or_cancel_keeps_selection(
    workspace, monkeypatch, answer
):
    from qiaoma.widgets import ime

    monkeypatch.setattr(ime, "WINDOWS", True)
    monkeypatch.setattr(ime, "ask_text", lambda: answer)
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        editor = app.screen.editor
        source = editor.text
        editor.move_cursor((0, 6))
        editor.move_cursor((0, 0), select=True)
        selected = editor.selection
        await pilot.press("ctrl+t")
        if answer:
            assert editor.text == answer + source[6:]
            assert editor.cursor_location == (0, len(answer))
            await pilot.press("ctrl+z")
        else:
            assert editor.selection == selected
        assert editor.text == source
        assert not app.state.attempts_on(date.today())


async def test_native_entry_failure_never_touches_source(workspace, monkeypatch):
    from qiaoma.widgets import ime

    def unavailable():
        raise OSError("desktop unavailable")

    monkeypatch.setattr(ime, "WINDOWS", True)
    monkeypatch.setattr(ime, "ask_text", unavailable)
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        editor = app.screen.editor
        before = editor.text
        await pilot.press("ctrl+t")
        assert editor.text == before and editor.has_focus
        await pilot.press("ctrl+b", "f3")
        field = app.screen.query_one(Input)
        monkeypatch.setattr(ime, "ask_text", lambda: "练习　甲.zip")
        await pilot.press("ctrl+t")
        assert field.value == "练习　甲.zip"
        assert editor.text == before


async def test_native_entry_does_not_run_on_other_platforms_or_read_only(
    workspace, monkeypatch
):
    from qiaoma.widgets import ime

    monkeypatch.setattr(ime, "ask_text", lambda: pytest.fail("unexpected native UI"))
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        editor = app.screen.editor
        before = editor.text
        monkeypatch.setattr(ime, "WINDOWS", False)
        await pilot.press("ctrl+t")
        monkeypatch.setattr(ime, "WINDOWS", True)
        editor.read_only = True
        await pilot.press("ctrl+t")
        commit(editor, "\u3000")
        await pilot.pause()
        assert editor.text == before


async def test_long_chinese_path_tracks_horizontal_scroll_and_resize(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test(size=(32, 16)) as pilot:
        await pilot.press("ctrl+b", "f3")
        field = app.screen.query_one(Input)
        path = "中文　练习" * 12 + ".zip"
        app.post_message(events.Paste(path))
        await pilot.pause()
        for size in [(40, 16), (120, 30), (32, 16)]:
            await pilot.resize_terminal(*size)
            await pilot.pause()
            assert field.value == path
            assert app.cursor_position == field.cursor_screen_offset
            assert app.cursor_position in field.content_region


@pytest.mark.parametrize(
    ("bad", "hint"),
    [
        ("if True：", "半角 :"),
        ("x = （1）", "半角 ("),
        ("x　= 1", "半角空格"),
        ("x = “中文”", '半角 "'),
        ("x = 1，2", "半角 ,"),
        ("总价 = 12，2", "半角 ,"),
        ("总价　= 1", "半角空格"),
    ],
)
def test_chinese_punctuation_feedback_is_specific(workspace, bad, hint):
    from qiaoma.core.runner import run_check

    ex = QiaomaApp(workspace).manifest.exercises[0]
    source = ("# 中文　注释\n" + bad + "\n").encode()
    path = ex.path(workspace)
    path.write_bytes(source)
    result = run_check(workspace, ex)
    assert result.status == "failed" and not result.internal_error
    assert "第 2 行" in result.message and hint in result.message
    assert path.read_bytes() == source


@pytest.mark.parametrize("extra", ["", "if True\n    pass\n"])
def test_valid_chinese_in_strings_never_suggests_replacement(workspace, extra):
    from qiaoma.core.runner import run_check

    ex = QiaomaApp(workspace).manifest.exercises[0]
    source = 'change = 65\nprint("中文　“原样”：，（）")\n' + extra
    ex.path(workspace).write_bytes(source.encode())
    result = run_check(workspace, ex)
    assert result.status == ("failed" if extra else "passed")
    assert "半角" not in result.message
