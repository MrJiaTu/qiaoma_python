"""每日计划与目标调整。"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.events import Resize
from textual.geometry import Size
from textual.screen import ModalScreen
from textual.widgets import Static

from ..core.plan import GOALS, MAX_GOAL, format_plan, next_item, set_goals

if TYPE_CHECKING:
    from ..app import QiaomaApp


def format_plan_keys(width: int, *, can_start: bool) -> Text:
    """给常用入口固定位置，目标调整和选课提示各占一行。"""
    if width >= 47:
        adjust = "↑↓ 选目标  ←→ 调整题量  0 关闭此项  ·  自动保存"
        start = " Enter 开始计划 "
        follow = "F7 复习  F8 直接续学"
        browse = "F4 选课  F5 统计 → Tab 报告  Esc 返回"
    elif width >= 29:
        adjust = "↑↓ 选目标  ←→ 调整  0 关闭"
        start = " Enter 开始 "
        follow = "F7 复习  F8 续学"
        browse = "F4 选课  F5 统计  Esc 返回"
    else:
        adjust = "↑↓目标 ←→调整 0关闭"
        start = "Enter开始"
        follow = "F7复习 F8续学"
        browse = "F4选课 F5统计 Esc返回"
    keys = Text(adjust + "\n")
    if can_start:
        keys.append(start, "bold #0b1322 on #53dfc2")
        keys.append(" " if width < 47 else "  ")
    keys.append(follow, "bold #87bfff")
    keys.append("\n" + browse)
    return keys


class PlanModal(ModalScreen[str | None]):
    DEFAULT_CSS = """
    PlanModal { align: center middle; background: #0b1322 85%; }
    PlanModal > VerticalScroll {
        width: 76;
        max-width: 96%;
        height: auto;
        max-height: 96%;
        border: round #37506c;
        background: #111e32;
        color: #ecf3ff;
        padding: 1 3;
        scrollbar-size-vertical: 1;
    }
    PlanModal.compact > VerticalScroll { padding: 0 1; }
    PlanModal #plan-keys {
        margin-top: 1;
        padding: 0 1;
        background: #192b43;
        color: #a2b8d2;
    }
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("up", "select_goal(-1)", "上一项", priority=True),
        Binding("down", "select_goal(1)", "下一项", priority=True),
        Binding("left", "adjust(-1)", "减少目标", priority=True),
        Binding("right", "adjust(1)", "增加目标", priority=True),
        ("0", "disable", "关闭目标"),
        ("enter", "start", "开始计划"),
        ("f4", "map", "自由选课"),
        ("f7", "review", "复习"),
        ("f8", "resume", "直接续学"),
        ("f5", "stats", "学习统计"),
        ("escape", "cancel", "返回"),
    ]

    def __init__(self, app_ref: QiaomaApp) -> None:
        super().__init__()
        self._app_ref = app_ref
        self.selected = 0
        self._layout_size: Size | None = None

    def compose(self) -> ComposeResult:
        plan, keys = self._content(self.app.size)
        with VerticalScroll():
            yield Static(plan, id="plan-summary")
            yield Static(keys, id="plan-keys")

    def on_resize(self, event: Resize) -> None:
        if event.size != self._layout_size:
            self._update_plan(event.size)

    def _content(self, size: Size) -> tuple[Text, Text]:
        """首帧直接排好两块内容，按窗口宽度扣除边框、内边距和一列滚动条。"""
        self._layout_size = size
        compact = size.width < 70 or size.height < 23
        self.set_class(compact, "compact")
        width = max(1, min(76, size.width * 96 // 100) - (5 if compact else 9))
        state = self._app_ref.refresh_state()
        manifest = self._app_ref.manifest
        plan = format_plan(
            state,
            manifest,
            width=width,
            selected=tuple(GOALS)[self.selected],
            compact=size.height < 18,
        )
        keys = format_plan_keys(
            width - 2, can_start=next_item(state, manifest) is not None
        )
        return plan, keys

    def _update_plan(self, size: Size | None = None) -> None:
        plan, keys = self._content(size or self.app.size)
        self.query_one("#plan-summary", Static).update(plan)
        self.query_one("#plan-keys", Static).update(keys)

    def action_select_goal(self, step: int) -> None:
        self.selected = (self.selected + step) % len(GOALS)
        self._update_plan()

    def action_adjust(self, step: int | None) -> None:
        state = self._app_ref.refresh_state()
        key = tuple(GOALS)[self.selected]
        value = state.daily_goals[key] + step if step is not None else 0
        if 0 <= value <= MAX_GOAL:
            try:
                set_goals(state, **{key: value})
            except (OSError, ValueError) as error:
                self.notify(f"目标未保存 · {error}", severity="error")
        self._update_plan()

    def action_disable(self) -> None:
        self.action_adjust(None)

    def action_start(self) -> None:
        if next_item(self._app_ref.refresh_state(), self._app_ref.manifest):
            self.dismiss("start")
        else:
            self._update_plan()

    def action_review(self) -> None:
        self.dismiss("review")

    def action_resume(self) -> None:
        self.dismiss("resume")

    def action_map(self) -> None:
        self.dismiss("map")

    def action_stats(self) -> None:
        self.dismiss("stats")

    def action_cancel(self) -> None:
        self.dismiss(None)
