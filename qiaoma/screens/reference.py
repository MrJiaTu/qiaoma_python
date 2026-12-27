"""通过主动操作打开的第三级提示。"""

from __future__ import annotations

from typing import ClassVar

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Static

from ..core.display import symbols
from ..core.manifest import Exercise, reference_code
from ..widgets.editor import PythonEditor


class ReferenceModal(ModalScreen[None]):
    DEFAULT_CSS = """
    ReferenceModal { align: center middle; background: #0b1322 85%; }
    ReferenceModal > Vertical {
        width: 94%;
        max-width: 96;
        max-height: 88%;
        border: round #37506c;
        border-title-color: #53dfc2;
        border-title-style: bold;
        border-subtitle-color: #a2b8d2;
        background: #111e32;
        color: #ecf3ff;
        padding: 0 1;
    }
    ReferenceModal .topic {
        background: #192b43;
        color: #a2b8d2;
        padding: 0 1;
        max-height: 30%;
        margin-bottom: 1;
    }
    ReferenceModal PythonEditor, ReferenceModal PythonEditor:focus {
        height: 1fr;
        border: none;
        background: #111e32;
        scrollbar-size-vertical: 1;
        scrollbar-color: #37506c;
        scrollbar-background: #111e32;
    }
    ReferenceModal .guide {
        text-align: center;
        color: #87bfff;
        background: #192b43;
    }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape,ctrl+r", "close", "返回做题", priority=True)
    ]

    def __init__(self, exercise: Exercise) -> None:
        super().__init__()
        self.exercise = exercise

    def compose(self) -> ComposeResult:
        with Vertical() as panel:
            code = reference_code(self.exercise)
            panel.styles.height = len(code.splitlines()) + 9
            panel.border_title = "3 / 3   参考解答   ·   只读"
            heading = Text(self.exercise.title, style="bold #ecf3ff")
            if self.exercise.hints:
                heading.append("\n" + self.exercise.hints[-1], "#a2b8d2")
            yield Static(heading, classes="topic")
            yield PythonEditor(
                code,
                read_only=True,
                show_line_numbers=True,
                id="reference-code",
            )
            yield Static(
                symbols("↑↓ 滚动    Esc 返回做题    不会覆盖你的代码"), classes="guide"
            )

    def action_close(self) -> None:
        self.dismiss(None)
