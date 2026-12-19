"""学习统计与错题、收藏复习入口。"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import OptionList, Static
from textual.widgets.option_list import Option

from ..widgets.stats import format_stats

if TYPE_CHECKING:
    from ..app import QiaomaApp


class StatsModal(ModalScreen[None]):
    DEFAULT_CSS = """
    StatsModal { align: center middle; }
    StatsModal > Vertical {
        width: 68;
        max-width: 96%;
        height: auto;
        max-height: 96%;
        border: round $accent;
        background: $surface;
        padding: 1 2;
    }
    """
    BINDINGS: ClassVar[list[BindingType]] = [("escape", "cancel", "返回")]

    def __init__(self, app_ref: QiaomaApp) -> None:
        super().__init__()
        self._stats = app_ref.state.stats(app_ref.manifest)

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Static(format_stats(self._stats), id="stats-summary")
            yield Static(
                "\n[dim]每天完成一次检查即可打卡，未删除标记的题目不计入。[/dim]"
            )
            yield Static("[dim]Esc 返回[/dim]")

    def action_cancel(self) -> None:
        self.dismiss(None)


class ReviewModal(ModalScreen[tuple[str, str] | None]):
    """从当前可访问的错题或收藏中选择复习起点。"""

    DEFAULT_CSS = """
    ReviewModal { align: center middle; }
    ReviewModal > Vertical {
        width: 74;
        max-width: 96%;
        height: 80%;
        border: round $accent;
        background: $surface;
        padding: 1 2;
    }
    ReviewModal OptionList { height: 1fr; margin: 1 0; border: none; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("tab,shift+tab", "switch_source", "切换列表", priority=True),
        ("escape", "cancel", "返回"),
    ]
    SOURCES: ClassVar[dict[str, str]] = {"mistakes": "错题本", "favorites": "收藏夹"}

    def __init__(self, app_ref: QiaomaApp) -> None:
        super().__init__()
        self._queues = {
            key: app_ref.state.review_exercises(app_ref.manifest, key)
            for key in self.SOURCES
        }
        self.source = next((k for k in self.SOURCES if self._queues[k]), "mistakes")

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Static(id="review-tabs")
            yield OptionList()
            yield Static(
                "[dim]Tab 切换列表    ↑↓ 选题    Enter 从这里复习    Esc 返回[/dim]"
            )

    def on_mount(self) -> None:
        self._show_source()

    def action_switch_source(self) -> None:
        self.source = "favorites" if self.source == "mistakes" else "mistakes"
        self._show_source()

    def _show_source(self) -> None:
        tabs = Text("复习    ", style="bold")
        for key, name in self.SOURCES.items():
            label = f" {name} {len(self._queues[key])} "
            tabs.append(label, "reverse cyan" if self.source == key else "dim")
            tabs.append("  ")
        self.query_one("#review-tabs", Static).update(tabs)
        exercises = self._queues[self.source]
        choices = self.query_one(OptionList)
        choices.clear_options()
        if exercises:
            choices.add_options(
                Option(Text(f"{ex.id}   {ex.title}"), id=ex.id) for ex in exercises
            )
            choices.highlighted = 0
        else:
            message = (
                "暂无错题。检查失败的题目会出现在这里，通过后自动移出。"
                if self.source == "mistakes"
                else "还没有收藏。做题时按 F6 即可收藏当前题目。"
            )
            choices.add_option(Option(message, disabled=True))
        choices.focus()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option_id is not None:
            self.dismiss((self.source, event.option_id))

    def action_cancel(self) -> None:
        self.dismiss(None)
