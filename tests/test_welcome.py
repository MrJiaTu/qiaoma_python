"""热身只改动示例，按键在窄屏和全屏都可用。"""

import pytest
from textual.app import App
from textual.containers import VerticalScroll
from textual.widgets import Static

from qiaoma.screens.welcome import WelcomeModal, _trial_error
from qiaoma.widgets.editor import PythonEditor


@pytest.mark.parametrize(
    "source",
    ["total = 3 * 4", "total=4*3", "total = (3 * 4)  # 3 盒，每盒 4 支"],
)
def test_trial_accepts_equivalent_expressions(source):
    assert _trial_error(source) is None


@pytest.mark.parametrize(
    "source,advice",
    [
        ("total = 3 + 4", "得到 7"),
        ("total = 12", "写出"),
        ("total = 2 * 6", "盒数"),
        ("total = 3 × 4", "英文"),
        ("3 * 4", "total ="),
        ("total = 3 * 4\nprint(total)", "一行"),
        ("total = 3 * 4; print(total)", "保留"),
    ],
)
def test_trial_explains_what_needs_changing(source, advice):
    assert advice in _trial_error(source)


def test_trial_never_executes_input(tmp_path):
    marker = tmp_path / "marker"
    assert _trial_error(f"total = open({str(marker)!r}, 'w')")
    assert not marker.exists()


@pytest.mark.parametrize("key", ["ctrl+s", "enter", "f12"])
@pytest.mark.parametrize("width", [32, 40])
async def test_trial_uses_selected_sign_and_keeps_input_on_resize(key, width):
    app = App()
    async with app.run_test(size=(width, 16)) as pilot:
        choices = []
        screen = WelcomeModal("变量与类型 · 第 1/10 题")
        app.push_screen(screen, choices.append)
        await pilot.pause()
        panel = screen.query_one(VerticalScroll)
        code = screen.query_one(PythonEditor)
        note = screen.query_one("#welcome-note", Static)
        assert not code.display and panel.max_scroll_y == 0
        await pilot.press("enter")
        assert code.has_focus and code.selected_text == "+"
        await pilot.press("ctrl+s")
        assert panel.max_scroll_y == 0 and "得到 7" in str(note.render())
        await pilot.press("f1")
        assert "4 + 4 + 4" in str(note.render()) and panel.max_scroll_y == 0
        await pilot.press("-", "f2")
        assert code.selected_text == "+"
        await pilot.press("*")
        assert code.text == "total = 3 * 4"
        await pilot.resize_terminal(90, 28)
        await pilot.pause()
        assert code.text == "total = 3 * 4" and panel.max_scroll_y == 0
        await pilot.press(key)
        assert "热身通过" in str(screen.query_one("#welcome-body", Static).render())
        assert not code.display and not choices
        await pilot.resize_terminal(width, 16)
        await pilot.pause()
        assert panel.max_scroll_y == 0
        await pilot.press("enter")
        assert choices == ["start"]


@pytest.mark.parametrize(
    "keys,result",
    [
        (("escape",), "skip"),
        (("enter", "-", "escape"), "skip"),
        (("enter", "*", "enter", "f4"), "map"),
        (("enter", "*", "enter", "ctrl+g"), "plan"),
    ],
)
async def test_skip_and_navigation(keys, result):
    app = App()
    async with app.run_test() as pilot:
        choices = []
        app.push_screen(WelcomeModal(), choices.append)
        await pilot.pause()
        await pilot.press(*keys)
        assert choices == [result]
