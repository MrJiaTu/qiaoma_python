"""字体兼容模式只替换界面装饰，保留学习内容和实际列宽。"""

from dataclasses import replace

import pytest
from rich.cells import cell_len
from rich.text import Text
from textual.containers import VerticalScroll

from qiaoma import cli
from qiaoma.app import QiaomaApp
from qiaoma.core.plan import format_plan
from qiaoma.core.runner import CaseResult, CheckResult
from qiaoma.screens.exlist import format_exercise_line
from qiaoma.screens.plan import format_plan_keys
from qiaoma.widgets.cases import format_cases
from qiaoma.widgets.stats import format_report, format_stats

DECORATIONS = "━─▸✓×🔒✔▶★▒▓↳░█↑↓→←○▁▂▃▄▅▆▇"


@pytest.fixture
def plain():
    from qiaoma.core.display import PLAIN

    token = PLAIN.set(True)
    try:
        yield
    finally:
        PLAIN.reset(token)


def test_plain_is_an_explicit_per_invocation_option(monkeypatch):
    seen = []

    def start(args):
        from qiaoma.core.display import symbols

        seen.append(symbols("✓"))

    monkeypatch.setattr(cli, "_cmd_start", start)
    cli.main(["--plain"])
    cli.main(["start"])
    assert seen == ["+", "✓"]
    with pytest.raises(SystemExit) as caught:
        cli.main(["--pla"])
    assert caught.value.code == 2


def test_plain_list_has_simple_table_and_chinese(workspace, capsys):
    cli.main(["--plain", "-w", str(workspace), "list"])
    output = capsys.readouterr().out
    assert "变量与类型" in output and "|" in output
    assert not any("\u2500" <= c <= "\u259f" for c in output)


def test_plain_preserves_width_titles_case_names_and_lock(workspace, plain):
    from qiaoma.core.display import symbols

    for mark in DECORATIONS:
        assert cell_len(symbols(mark)) == cell_len(mark)
        assert symbols(mark) not in DECORATIONS
    app = QiaomaApp(workspace)
    first, locked = app.manifest.exercises[:2]
    title = "原字★🔒✓"
    item = replace(first, title=title)
    line = format_exercise_line(app.state, app.manifest, item)
    assert title in Text.from_markup(line).plain
    line = format_exercise_line(app.state, app.manifest, locked)
    assert "锁" in line and "???" in line and locked.title not in line
    assert "🔒" not in app.state.lock_message(app.manifest, locked)
    cases = CheckResult("failed", "", cases=(CaseResult(title, False),))
    assert "x " + title in format_cases(cases).plain


@pytest.mark.parametrize("width", [32, 40, 80, 120])
def test_plain_stats_keep_numbers_and_width(workspace, plain, width):
    app = QiaomaApp(workspace)
    state, course = app.state, app.manifest
    state.record_result("variables01", "passed")
    for view in (
        format_stats(state.stats(course), width=width),
        format_report(state, course, width=width),
        format_plan(state, course, width=width),
        format_plan_keys(width, can_start=True),
    ):
        assert not set(DECORATIONS).intersection(view.plain)
        assert all(cell_len(line) <= width for line in view.plain.splitlines())
    assert "1/3" in format_stats(state.stats(course), width=width).plain


async def test_plain_editor_and_popups_keep_original_text(workspace, plain):
    app = QiaomaApp(workspace)
    sample = f"# 中文　{DECORATIONS}\n"
    path = app.manifest.exercises[0].path(workspace)
    path.write_bytes(sample.encode())
    async with app.run_test(size=(32, 16)) as pilot:
        editor = app.screen.editor
        for size in [(32, 16), (40, 16), (80, 24), (120, 30)]:
            await pilot.resize_terminal(*size)
            assert editor.styles.border.top[0] == "ascii"
            assert editor.get_line(0).plain == sample.rstrip()
            await pilot.press("ctrl+o")
            panel = app.screen.query_one(VerticalScroll)
            assert panel.styles.border.top[0] == "ascii"
            assert "↑" not in str(panel.border_subtitle)
            for scrollbar in (panel.vertical_scrollbar, panel.horizontal_scrollbar):
                bar = scrollbar.renderer.render_bar(
                    size=7,
                    window_size=4,
                    virtual_size=13,
                    position=1,
                    vertical=scrollbar.vertical,
                )
                assert all(part.text.isascii() for part in bar.segments)
                assert any(part.style and part.style.meta for part in bar.segments)
            await pilot.press("escape")
            assert editor.has_focus and editor.text == sample
        await pilot.press("ctrl+q")
    assert path.read_bytes() == sample.encode()


async def test_plain_welcome_and_menu_borders(workspace, plain):
    from textual.widgets import Input

    from qiaoma.screens.exlist import CoursePanel

    app = QiaomaApp(workspace, show_welcome=True)
    async with app.run_test(size=(32, 16)) as pilot:
        await pilot.pause()
        assert app.screen.query_one(VerticalScroll).styles.border.top[0] == "ascii"
        await pilot.press("enter")
        assert app.screen.query_one("#welcome-code").styles.border.top[0] == "ascii"
        await pilot.press("*", "enter", "enter")
        editor = app.screen.editor
        for key, panel in [
            ("f10", VerticalScroll),
            ("ctrl+g", VerticalScroll),
            ("ctrl+b", Input),
            ("f3", CoursePanel),
            ("f4", CoursePanel),
        ]:
            await pilot.press(key)
            assert app.screen.query_one(panel).styles.border.top[0] == "ascii"
            await pilot.press("escape")
            assert editor.has_focus


async def test_normal_app_has_round_borders_after_plain(workspace):
    from qiaoma.core.display import PLAIN

    token = PLAIN.set(True)
    try:
        QiaomaApp(workspace)
    finally:
        PLAIN.reset(token)
    app = QiaomaApp(workspace)
    async with app.run_test():
        assert app.screen.editor.styles.border.top[0] == "round"
