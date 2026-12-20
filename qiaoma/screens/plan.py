"""每日计划与目标调整。"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.events import Resize
from textual.screen import ModalScreen
from textual.widgets import Static

from ..core.plan import GOALS, MAX_GOAL, format_plan, next_item, set_goals

if TYPE_CHECKING:
    from ..app import QiaomaApp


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
        ("f5", "stats", "学习统计"),
        ("escape", "cancel", "返回"),
    ]

    def __init__(self, app_ref: QiaomaApp) -> None:
        super().__init__()
        self._app_ref = app_ref
        self.selected = 0

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            yield Static(id="plan-summary")
            yield Static(id="plan-keys")

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width < 70 or event.size.height < 23, "compact")
        self.call_after_refresh(self._update_plan)

    def _update_plan(self) -> None:
        # 给滚动条预留一列，避免调整窗口时标题因换行反复触发滚动。
        width = self.query_one(VerticalScroll).content_size.width - 1
        state = self._app_ref.refresh_state()
        manifest = self._app_ref.manifest
        plan = format_plan(
            state,
            manifest,
            width=width,
            selected=tuple(GOALS)[self.selected],
            compact=self.size.height < 18,
        )
        self.query_one("#plan-summary", Static).update(plan)
        keys = Text(
            "↑↓ 选目标  ←→ 调整题量  0 关闭此项  ·  自动保存\n"
            if width >= 50
            else "↑↓ 选目标  ←→ 调整  0 关闭\n"
        )
        if next_item(state, manifest):
            keys.append(" Enter 开始计划 ", "bold #0b1322 on #53dfc2")
            keys.append("  " if width >= 46 else "\n")
        keys.append(
            "F4 选课  F5 统计 → Tab 报告  Esc 返回"
            if width >= 46
            else "F4选课 F5统计→Tab报告 Esc返回"
        )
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

    def action_map(self) -> None:
        self.dismiss("map")

    def action_stats(self) -> None:
        self.dismiss("stats")

    def action_cancel(self) -> None:
        self.dismiss(None)
