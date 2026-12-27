"""整组中文标签、真实窄屏和编辑器缓存回归。"""

from dataclasses import replace
from datetime import date

import pytest
from rich.cells import cell_len
from textual.containers import VerticalScroll
from textual.widgets import Static, TextArea

from qiaoma.app import QiaomaApp
from qiaoma.core.manifest import load_manifest
from qiaoma.core.plan import format_plan
from qiaoma.core.runner import CaseResult, CheckResult
from qiaoma.core.state import State
from qiaoma.core.workspace import init_workspace
from qiaoma.screens.exercise import ExerciseScreen
from qiaoma.screens.keys import KeysModal, format_key_guide, shortcut_bar
from qiaoma.screens.plan import format_plan_keys
from qiaoma.widgets.cases import format_cases
from qiaoma.widgets.stats import format_report, format_stats


def test_shortcut_groups_always_fit_and_keep_mouse_actions():
    for width in range(24, 201):
        bar = shortcut_bar(ExerciseScreen.BINDINGS, width)
        assert 1 <= len(bar.plain.splitlines()) <= 2
        assert all(cell_len(line) <= width for line in bar.plain.splitlines())
        for text in ("F1 提示", "F11 按键", "Ctrl+S 检查", "Esc 退出"):
            assert any(
                text in " ".join(line.split()) for line in bar.plain.splitlines()
            )
        assert "@click" in bar.spans[0].style.meta


@pytest.mark.parametrize("width", [32, 34, 38, 40, 48, 56, 68])
def test_reports_and_results_use_real_terminal_width(workspace, width):
    state = State.load(workspace)
    course = load_manifest(workspace)
    course.exercises[0] = replace(course.exercises[0], title="很长的标题" * 10)
    course.topics[0] = replace(course.topics[0], name="很长的课题" * 10)
    state.record_result("strings01", "failed")
    state.record_help("variables01", 2)
    checks = CheckResult(
        "failed",
        "检查未通过",
        cases=(
            CaseResult("原始输入", True),
            CaseResult("失败的边界", False),
            CaseResult("场景名" * 14, True),
        ),
    )
    cases = format_cases(checks, width=width)
    assert cases.plain.index("× 失败的边界") < cases.plain.index("✓ 原始输入")
    for view in (
        cases,
        format_stats(state.stats(course), width=width),
        format_report(state, course, width=width),
        format_plan(state, course, width=width),
    ):
        assert all(cell_len(line) <= width for line in view.plain.splitlines()), (
            view.plain
        )
    assert "…" in cases.plain


async def test_40_columns_shows_instructions_without_modifying_source(tmp_path):
    course = init_workspace(tmp_path / "窄屏")
    app = QiaomaApp(course)
    source = app.manifest.exercises[0].path(course)
    before = source.read_bytes()
    async with app.run_test(size=(40, 16)) as pilot:
        screen = app.screen
        await pilot.pause()
        editor = screen.editor
        assert editor.cursor_location == (3, 0)
        assert editor.scroll_y > 0 and editor.text == before.decode("utf-8")
        assert not screen._dirty
        await pilot.press("f11")
        assert isinstance(app.screen, KeysModal)
        assert "Ctrl+R" in str(app.screen.query_one("#key-guide", Static).render())
        assert app.screen.query_one(VerticalScroll).max_scroll_y > 0
        await pilot.press("escape")
        editor.move_cursor((10, 3))
        await pilot.resize_terminal(100, 30)
        await pilot.resize_terminal(40, 16)
        await pilot.pause()
        assert editor.cursor_location == (10, 3)
        assert source.read_bytes() == before
        assert app.state.attempts_on(date.today()) == 0


async def test_long_title_badges_and_input_survive_resize(workspace):
    app = QiaomaApp(workspace)
    first = app.manifest.exercises[0]
    app.manifest.exercises[0] = replace(first, title="中英 Python 混排题目" * 8)
    app.state.toggle_favorite(first.id)
    app.state.record_result(first.id, "failed")
    async with app.run_test(size=(40, 16)) as pilot:
        for width, height in [(40, 16), (80, 24), (120, 30), (32, 16)]:
            await pilot.resize_terminal(width, height)
            await pilot.pause()
            bar = app.screen.query_one("#title-bar", Static)
            assert bar.size.height <= 2
            text = str(bar.render())
            assert "★" in text and "错题" in text and "…" in text
            assert app.screen.editor.has_focus


async def test_editor_cache_survives_undo_redo_and_suppressed_events(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        editor = app.screen.editor
        with editor.prevent(TextArea.Changed):
            editor.load_text("value = 10\nx = 2")
        assert editor.get_line(0).plain == "value = 10"
        editor.insert("0", (0, 10))
        assert editor.get_line(0).plain == "value = 100"
        editor.undo()
        assert editor.get_line(0).plain == "value = 10"
        editor.redo()
        assert editor.get_line(0).plain == "value = 100"
        await pilot.pause()
        assert editor.get_line(1).plain == "x = 2"


def test_narrow_plan_and_shortcut_guide_have_no_orphan_labels(workspace):
    course = load_manifest(workspace)
    state = State.load(workspace)
    states = [state, State(workspace, {e.id for e in course.exercises}, None)]
    states[0].daily_goals = {"new": 99, "challenge": 99, "review": 99}
    for width in range(23, 80):
        guide = format_key_guide(width)
        assert all(cell_len(line) <= width for line in guide.plain.splitlines())
        assert all(len(line.split()) >= 2 for line in guide.plain.splitlines()[:15])
        for can_start in (True, False):
            keys = format_plan_keys(width, can_start=can_start)
            assert all(cell_len(line) <= width for line in keys.plain.splitlines())
            assert "F7" in keys.plain and "F8" in keys.plain
            assert ("Enter" in keys.plain) == can_start
        if width >= 24:
            for sample in states:
                summary = format_plan(sample, course, width=width)
                assert all(
                    cell_len(line) <= width for line in summary.plain.splitlines()
                ), summary.plain


async def test_plan_shortcuts_are_visible_without_scrolling(workspace):
    app = QiaomaApp(workspace, show_plan=True)
    async with app.run_test(size=(32, 16)) as pilot:
        for width, height in ((32, 16), (40, 16), (80, 24), (120, 30)):
            await pilot.resize_terminal(width, height)
            await pilot.pause()
            keys = app.screen.query_one("#plan-keys", Static)
            assert "F8" in str(keys.render())
            assert keys.size.height == 3
            assert app.screen.query_one(VerticalScroll).max_scroll_y == 0
        await pilot.press("f8")
        assert isinstance(app.screen, ExerciseScreen)


@pytest.mark.parametrize("review", [False, True])
async def test_first_instructions_fit_after_live_resize(tmp_path, review):
    root = init_workspace(tmp_path / "中文 课程")
    if review:
        with State.load(root).edit() as state:
            state.mark_done("variables01")
    app = QiaomaApp(root, review_source="due" if review else None)
    async with app.run_test(size=(80, 24)) as pilot:
        screen = app.screen
        for width, height in [
            (32, 16),
            (40, 16),
            (50, 18),
            (66, 20),
            (120, 30),
            (80, 24),
        ]:
            await pilot.resize_terminal(width, height)
            await pilot.pause()
            panel = screen.result_panel
            message = str(panel.render())
            assert "我还没做完" in message and "Ctrl+S" in message
            assert all(
                cell_len(line) <= panel.size.width for line in message.splitlines()
            )
            if review:
                assert "F10" in message and "Ctrl+R" in message
                assert cell_len(str(panel.border_subtitle)) <= width - 6
            assert screen.editor.has_focus and not screen._dirty
        assert State.load(root).attempts_on(date.today()) == 0
