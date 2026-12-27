"""按完整 Python 源码着色，保留 TextArea 的编辑、选区和光标行为。"""

from __future__ import annotations

import re

from pygments.lexers.python import PythonLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, String
from rich.style import Style
from rich.text import Text
from textual import events
from textual.message import Message
from textual.widgets import TextArea
from textual.widgets.text_area import TextAreaTheme

from .ime import committed_text

_THEME = TextAreaTheme(
    name="qiaoma",
    base_style=Style(color="#ecf3ff", bgcolor="#111e32"),
    gutter_style=Style(color="#8099b7", bgcolor="#111e32"),
    cursor_style=Style(color="#111e32", bgcolor="#8ef5dc"),
    cursor_line_style=Style(bgcolor="#192b43"),
    cursor_line_gutter_style=Style(color="#8ef5dc", bgcolor="#192b43", bold=True),
    bracket_matching_style=Style(color="#ffe199", bgcolor="#384867", bold=True),
    selection_style=Style(bgcolor="#365780"),
)

_LEXER = PythonLexer()
_COLORS = {
    Keyword: "#ceb0ff",
    Number: "#ffbf78",
    String: "#ade69b",
    Operator: "#ff91af",
    Name.Function: "#68e1cb",
    Name.Builtin: "#68e1cb",
    Name.Class: "#68e1cb",
    Name: "#94caff",
}
_LABELS = {
    "场景": "#86cbff",
    "题目": "#86cbff",
    "考点": "#ceb0ff",
    "任务": "#65e4cd",
    "要求": "#65e4cd",
    "完成": "#ade69b",
    "示例": "#ffc474",
    "输入": "#86cbff",
    "输出": "#ade69b",
    "边界": "#ffc474",
    "规则": "#ffc474",
    "计费": "#ffc474",
    "检查": "#ade69b",
    "格式": "#65e4cd",
    "思考": "#ceb0ff",
    "项目": "#ceb0ff",
}


def _style_comment(text: Text, start: int, comment: str) -> None:
    end = start + len(comment)
    if comment.startswith("# ==="):
        text.stylize("#506b8c", start, end)
    elif re.match(r"#\s*我还没做完", comment):
        text.stylize("bold #ffd477", start, end)
    elif re.match(r"#\s*.+?\d+\s*·", comment):
        text.stylize("bold #ecf3ff", start, end)
    else:
        text.stylize("#9bb4d0", start, end)
        label = re.match(r"#\s*【(.+?)】", comment)
        if label and label[1] in _LABELS:
            text.stylize(
                f"bold {_LABELS[label[1]]}",
                start + label.start(1) - 1,
                start + label.end(),
            )


def _highlight(source: str) -> list[Text]:
    # 按整篇分词再拆行，避免把跨行字符串里的 # 识别成题目注释。
    text = Text(source, end="", no_wrap=True)
    for start, token, value in _LEXER.get_tokens_unprocessed(source):
        end = start + len(value)
        if token in Comment:
            _style_comment(text, start, value)
        elif token in Name and source.startswith("(", end):
            text.stylize(_COLORS[Name.Function], start, end)
        else:
            for group, color in _COLORS.items():
                if token in group:
                    text.stylize(color, start, end)
                    break
    return list(text.split("\n", allow_blank=True))


class PythonEditor(TextArea):
    """只缓存当前文档。TextArea 渲染时会给每行追加光标等临时样式。"""

    def __init__(self, text: str = "", **kwargs) -> None:
        self._colored_lines: list[Text] = []
        super().__init__(text, **kwargs)
        self.register_theme(_THEME)
        self.theme = _THEME.name

    def on_key(self, event: events.Key) -> None:
        if not self.read_only and (text := committed_text(self, event)):
            self.replace(text, *self.selection, maintain_selection_offset=False)

    def on_resize(self) -> None:
        self.call_after_refresh(self.sync_input_cursor)

    def on_focus(self) -> None:
        self.call_after_refresh(self.sync_input_cursor)

    def sync_input_cursor(self) -> None:
        """软换行完成后重新定位终端光标。输入法用它定位候选窗。"""
        # 旧版 Textual 的卸载回调中 is_mounted 仍可能为真。
        if not self.is_attached or not self.has_focus or self.app.focused is not self:
            return
        self.scroll_cursor_visible(animate=False)
        if self.app.cursor_position != self.cursor_screen_offset:
            self.app.cursor_position = self.cursor_screen_offset
            self.refresh()

    def post_message(self, message: Message) -> bool:
        # TextArea 在载入、编辑、撤销和重做后都发送 Changed。在消息入队时失效，
        # 即使外层正在 prevent(Changed)，同步读取也不会用到旧颜色。
        if isinstance(message, TextArea.Changed):
            self._colored_lines = []
        return super().post_message(message)

    def get_line(self, line_index: int) -> Text:
        if not self._colored_lines:
            self._colored_lines = _highlight("\n".join(self.document.lines))
        return self._colored_lines[line_index].copy()
