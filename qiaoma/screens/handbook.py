"""答题时浏览知识手册，关闭后回到原题。"""

from __future__ import annotations

from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.events import Resize
from textual.screen import ModalScreen
from textual.widgets import Static

from ..core.display import symbols
from ..core.handbook import format_lesson, handbook


class HandbookModal(ModalScreen[None]):
    DEFAULT_CSS = """
    HandbookModal { align: center middle; background: #0b1322 85%; }
    HandbookModal > VerticalScroll {
        width: 80;
        max-width: 96%;
        height: auto;
        max-height: 96%;
        border: round #37506c;
        border-title-color: #53dfc2;
        border-title-style: bold;
        border-subtitle-color: #a2b8d2;
        background: #111e32;
        color: #ecf3ff;
        padding: 1 2;
        scrollbar-size-vertical: 1;
    }
    HandbookModal.narrow > VerticalScroll { padding: 0 1; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("left", "turn(-1)", "上一课", priority=True),
        Binding("right", "turn(1)", "下一课", priority=True),
        Binding("escape,f10", "close", "返回", priority=True),
    ]

    def __init__(self, topic_id: str) -> None:
        super().__init__()
        self._topics = tuple(handbook())
        self._index = self._topics.index(topic_id) if topic_id in self._topics else 0

    def compose(self) -> ComposeResult:
        with VerticalScroll() as frame:
            frame.border_subtitle = symbols("←→ 翻页   ↑↓ 滚动   Esc 返回")
            yield Static(id="handbook-body")

    def on_mount(self) -> None:
        self.query_one(VerticalScroll).focus()
        self.action_turn(0)

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width < 68 or event.size.height < 22, "narrow")

    def action_turn(self, delta: int) -> None:
        count = len(self._topics)
        self._index = (self._index + delta) % count
        frame = self.query_one(VerticalScroll)
        frame.border_title = f"知识手册 · {self._index + 1:02} / {count}"
        self.query_one("#handbook-body", Static).update(
            format_lesson(self._topics[self._index])
        )
        frame.scroll_home(animate=False)

    def action_close(self) -> None:
        self.dismiss(None)
