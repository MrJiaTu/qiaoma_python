"""学习统计与错题、收藏、专项练习入口。"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical, VerticalScroll
from textual.events import Resize
from textual.screen import ModalScreen
from textual.widgets import OptionList, Static
from textual.widgets.option_list import Option

from ..core.display import symbols
from ..core.report import build_report
from ..core.review import REVIEW_SOURCES
from ..widgets.stats import format_stats, render_report

if TYPE_CHECKING:
    from ..app import QiaomaApp


class StatsModal(ModalScreen[None]):
    DEFAULT_CSS = """
    StatsModal { align: center middle; background: #0b1322 85%; }
    StatsModal > VerticalScroll {
        width: 73;
        max-width: 96%;
        height: auto;
        max-height: 96%;
        border: round #37506c;
        border-title-color: #87bfff;
        border-subtitle-color: #a2b8d2;
        scrollbar-size-vertical: 1;
        background: #111e32;
        color: #ecf3ff;
        padding: 1 3;
    }
    StatsModal.narrow > VerticalScroll { padding: 0 1; }
    StatsModal #stats-review {
        margin-top: 1;
        padding: 0 1;
        background: #192b43;
        color: #a2b8d2;
    }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("tab,shift+tab", "toggle_report", "切换报告", priority=True),
        Binding("home", "first_line", "回到开头", priority=True),
        Binding("end", "last_line", "跳到末尾", priority=True),
        ("escape", "cancel", "返回"),
    ]

    def __init__(self, app_ref: QiaomaApp) -> None:
        super().__init__()
        self._stats = app_ref.state.stats(app_ref.manifest)
        self._report = build_report(app_ref.state, app_ref.manifest)
        self._show_report = False
        self._mistakes = len(app_ref.state.review_exercises(app_ref.manifest))
        self._favorites = len(
            app_ref.state.review_exercises(app_ref.manifest, "favorites")
        )
        self._targeted = len(
            app_ref.state.review_exercises(app_ref.manifest, "targeted")
        )

    def compose(self) -> ComposeResult:
        with VerticalScroll() as frame:
            frame.border_title = "Tab 查看学习报告"
            frame.border_subtitle = symbols("↑↓ 滚动   Esc 返回")
            # 首帧就有统计内容，后续按弹窗的实际可用宽度重排。
            yield Static(
                format_stats(self._stats, width=self.app.size.width), id="stats-summary"
            )
            yield Static(
                f"独立完成率 [bold #53dfc2]{self._report.independent_rate}[/]"
                f"  今日待复习 [bold #ffc474]{self._report.due}[/] 题\n"
                f"错题本 [bold]{self._mistakes}[/]  收藏夹 [bold]{self._favorites}[/]"
                f"  专项练习 [bold]{self._targeted}[/]"
                "  返回后按 F7 复习",
                id="stats-review",
            )

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width < 68, "narrow")
        self.call_after_refresh(self._update_summary)

    def _update_summary(self) -> None:
        width = self.query_one(VerticalScroll).content_size.width - 2
        content = (
            render_report(self._report, width=width)
            if self._show_report
            else format_stats(self._stats, width=width)
        )
        self.query_one("#stats-summary", Static).update(content)

    def action_first_line(self) -> None:
        self.query_one(VerticalScroll).scroll_home(animate=False)

    def action_last_line(self) -> None:
        self.query_one(VerticalScroll).scroll_end(animate=False)

    def action_toggle_report(self) -> None:
        self._show_report = not self._show_report
        frame = self.query_one(VerticalScroll)
        frame.border_title = (
            "Tab 返回学习统计" if self._show_report else "Tab 查看学习报告"
        )
        self.query_one("#stats-review").display = not self._show_report
        self._update_summary()
        frame.scroll_home(animate=False)

    def action_cancel(self) -> None:
        self.dismiss(None)


class ReviewModal(ModalScreen[tuple[str, str] | None]):
    """从当前可访问的复习清单中选择起点。"""

    DEFAULT_CSS = """
    ReviewModal { align: center middle; background: #0b1322 85%; }
    ReviewModal > Vertical {
        width: 74;
        max-width: 96%;
        height: 80%;
        max-height: 18;
        border: round #37506c;
        background: #111e32;
        color: #ecf3ff;
        padding: 1 2;
    }
    ReviewModal OptionList, ReviewModal OptionList:focus {
        height: 1fr;
        margin: 1 0;
        background: #192b43;
        border: round #37506c;
        padding: 0 1;
    }
    ReviewModal OptionList:focus > .option-list--option-highlighted {
        color: #0b1322;
        background: #53dfc2;
        text-style: bold;
    }
    ReviewModal OptionList > .option-list--option-disabled { color: #a2b8d2; }
    ReviewModal.targeted > Vertical { height: 90%; max-height: 20; }
    ReviewModal.compact > Vertical { padding: 0 1; height: 92%; }
    ReviewModal.compact OptionList { margin: 0; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("tab", "switch_source(1)", "下一列表", priority=True),
        Binding("shift+tab", "switch_source(-1)", "上一列表", priority=True),
        Binding("d", "show_due", "到期复习", priority=True),
        ("escape", "cancel", "返回"),
    ]
    SOURCES: ClassVar[dict[str, str]] = REVIEW_SOURCES

    def __init__(self, app_ref: QiaomaApp) -> None:
        super().__init__()
        self._queues = {
            key: app_ref.state.review_exercises(app_ref.manifest, key)
            for key in self.SOURCES
        }
        self._reasons = {
            ex.id: app_ref.state.recommendation_reason(app_ref.manifest, ex)
            for ex in self._queues["targeted"]
        }
        self._due_dates = {
            ex.id: app_ref.state.due_date(ex.id) for ex in self._queues["due"]
        }
        self._upcoming = app_ref.state.upcoming_review(app_ref.manifest)
        self.source = next((k for k in self.SOURCES if self._queues[k]), "mistakes")

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Static(id="review-tabs")
            yield OptionList()
            yield Static(id="review-note")
            yield Static(id="review-keys")

    def on_mount(self) -> None:
        self._show_source()

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width < 64 or event.size.height < 20, "compact")
        self._update_tabs()

    def action_switch_source(self, step: int) -> None:
        # 保留原有三个列表间的 Tab 循环，D 直达到期复习。
        sources = tuple(key for key in self.SOURCES if key != "due")
        if self.source == "due":
            self.source = sources[0 if step > 0 else -1]
        else:
            self.source = sources[(sources.index(self.source) + step) % len(sources)]
        self._show_source()

    def action_show_due(self) -> None:
        self.source = "due"
        self._show_source()

    def _update_tabs(self) -> None:
        compact = self.has_class("compact")
        width = max(20, self.size.width * 96 // 100 - (4 if compact else 6))
        tabs = Text("" if compact else "复习    ", style="bold")
        tiny = width < 43
        used = tabs.cell_len
        for index, (key, name) in enumerate(self.SOURCES.items()):
            if tiny:
                name = ("错题", "收藏", "专项", "到期")[index]
            if key == "due":
                name = "D 到期" if compact else "D 到期复习"
            label = f"{name} {len(self._queues[key])}"
            if not compact:
                label = f" {label} "
            length = Text(label).cell_len
            if index:
                gap = " " if compact else "  "
                if used + len(gap) + length > width:
                    tabs.append("\n")
                    used = 0
                else:
                    tabs.append(gap)
                    used += len(gap)
            used += length
            tabs.append(
                label, "#0b1322 on #53dfc2" if self.source == key else "#a2b8d2"
            )
        self.query_one("#review-tabs", Static).update(tabs)
        if self.source == "due":
            note = (
                "独立副本 · F10 不计求助\nF1 和 Ctrl+R 计求助。"
                if tiny
                else "独立副本 · F1 和 Ctrl+R 计求助，F10 不计。"
            )
        else:
            note = "这里直接编辑原文件，修改会保存。"
        self.query_one("#review-note", Static).update(Text(note, "#a2b8d2"))
        keys = (
            symbols("Tab切换 ↑↓选题 Enter开始 Esc返回")
            if tiny
            else symbols("Tab 切换  ↑↓ 选题  Enter 开始  Esc 返回")
        )
        if width < 32:
            keys = "Tab切换 Enter开始 Esc返回"
        self.query_one("#review-keys", Static).update(Text(keys, "#a2b8d2"))

    def _show_source(self) -> None:
        self.set_class(self.source == "targeted", "targeted")
        self._update_tabs()
        exercises = self._queues[self.source]
        choices = self.query_one(OptionList)
        choices.clear_options()
        if exercises:
            options = []
            for ex in exercises:
                label = Text(f"{ex.id}   {ex.title}")
                if self.source == "targeted":
                    label.append(f"\n  {symbols('↳')} {self._reasons[ex.id]}")
                elif self.source == "due":
                    due = self._due_dates[ex.id]
                    label.append(f"   {due:%m/%d} 到期" if due else "   首次复习")
                options.append(Option(label, id=ex.id))
            choices.add_options(options)
            choices.highlighted = 0
        else:
            messages = {
                "mistakes": "暂无错题。检查失败的题目会出现在这里，通过后自动移出。",
                "favorites": "还没有收藏。做题时按 F6 即可收藏当前题目。",
                "targeted": "暂无推荐。练习后会根据出错次数和课题推荐最多 5 道题。",
                "due": (
                    f"今天没有到期题目。下次复习 {self._upcoming[0]} · {self._upcoming[1]} 题"
                    if self._upcoming
                    else "今天没有到期题目。首次通过后，第二天开始复习。"
                ),
            }
            choices.add_option(Option(messages[self.source], disabled=True))
        choices.focus()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option_id is not None:
            self.dismiss((self.source, event.option_id))

    def action_cancel(self) -> None:
        self.dismiss(None)
