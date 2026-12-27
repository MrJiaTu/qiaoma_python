"""高亮仅影响渲染，不改写学员代码。"""

from __future__ import annotations

from rich.console import Console
from textual.app import App, ComposeResult

from qiaoma.widgets import editor
from qiaoma.widgets.editor import PythonEditor


class EditorApp(App):
    def compose(self) -> ComposeResult:
        yield PythonEditor(show_line_numbers=True, tab_behavior="indent", id="editor")


def color_at(widget: PythonEditor, row: int, part: str) -> str:
    line = widget.get_line(row)
    style = line.get_style_at_offset(Console(), line.plain.index(part))
    assert style.color is not None
    return style.color.name


def test_all_curriculum_instruction_labels_have_a_color():
    import re

    from qiaoma.core.workspace import packaged_curriculum

    labels = {
        label
        for file in (packaged_curriculum() / "exercises").rglob("*.py")
        for label in re.findall(
            r"^#\s*【([^】\n]+)】", file.read_text(encoding="utf-8"), re.M
        )
    }
    assert labels and labels <= editor._LABELS.keys()


async def test_python_colors_and_lesson_labels():
    app = EditorApp()
    async with app.run_test() as pilot:
        widget = app.query_one(PythonEditor)
        assert widget.theme == "qiaoma"
        widget.load_text(
            "# 变量与类型 01 · 食堂饭卡找零\n"
            "# 【场景】买一碗面\n"
            "# 我还没做完\n"
            "def change(money):\n"
            "    return money - 12.5  # 找零\n"
        )
        await pilot.pause()
        assert color_at(widget, 0, "变量") == "#ecf3ff"
        assert color_at(widget, 1, "【场景】") == "#86cbff"
        assert color_at(widget, 1, "买") == "#9bb4d0"
        assert color_at(widget, 2, "我") == "#ffd477"
        assert color_at(widget, 3, "def") == "#ceb0ff"
        assert color_at(widget, 3, "change") == "#68e1cb"
        assert color_at(widget, 4, "money") == "#94caff"
        assert color_at(widget, 4, "-") == "#ff91af"
        assert color_at(widget, 4, "12.5") == "#ffbf78"
        assert color_at(widget, 4, "# 找零") == "#9bb4d0"
        assert widget.get_line(5).plain == ""


async def test_editing_multiline_strings_and_empty_document():
    app = EditorApp()
    async with app.run_test() as pilot:
        widget = app.query_one(PythonEditor)
        assert widget.get_line(0).plain == ""
        widget.load_text('s = """你好\r\n# 我还没做完\r\n结束"""\r\n')
        assert color_at(widget, 1, "#") == "#ade69b"
        assert color_at(widget, 2, "结束") == "#ade69b"
        assert widget.get_line(3).plain == ""
        widget.load_text('s = "\n# 我还没做完')
        assert color_at(widget, 1, "#") == "#ffd477"
        widget.load_text("")
        await pilot.press("x", "=", "1")
        assert widget.get_line(0).plain == widget.text == "x=1"
        assert color_at(widget, 0, "1") == "#ffbf78"


async def test_cache_reuses_tokens_but_returns_independent_lines(monkeypatch):
    app = EditorApp()
    async with app.run_test():
        widget = app.query_one(PythonEditor)
        calls = []
        original = editor._LEXER.get_tokens_unprocessed

        def lex(source):
            calls.append(source)
            return original(source)

        monkeypatch.setattr(editor._LEXER, "get_tokens_unprocessed", lex)
        widget.load_text("a = 1\nb = 2")
        widget.get_line(0).append("temporary")
        widget.get_line(1).stylize("bold red")
        assert widget.get_line(0).plain == "a = 1"
        assert color_at(widget, 1, "b") == "#94caff"
        widget.load_text("a = 3")
        assert widget.get_line(0).plain == "a = 3"
        assert calls == ["a = 1\nb = 2", "a = 3"]
