"""题目列表弹窗：F3 的全局列表，或 F4 选定课题后的子列表。"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from rich.cells import cell_len
from rich.markup import escape
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical
from textual.events import Resize
from textual.screen import ModalScreen
from textual.widgets import Label, ListItem, ListView

from ..core.display import symbols
from ..core.manifest import DIFFICULTIES

if TYPE_CHECKING:  # pragma: no cover
    from ..app import QiaomaApp
    from ..core.manifest import Exercise, Manifest
    from ..core.state import State

_FILTERS = ("全部", *DIFFICULTIES)
_COLORS = {"基础": "#53dfc2", "进阶": "#87bfff", "挑战": "#ffc474"}


class CoursePanel(Vertical):
    """课程地图与题目列表共用的弹窗布局。"""

    DEFAULT_CSS = """
    CoursePanel {
        width: 94%;
        max-width: 84;
        height: 90%;
        max-height: 36;
        border: round #37506c;
        border-title-color: #53dfc2;
        border-title-style: bold;
        background: #111e32;
        color: #ecf3ff;
    }
    CoursePanel.topic-list { max-height: 19; }
    CoursePanel > Label { width: 100%; padding: 0 2; }
    CoursePanel > .heading { margin-top: 1; }
    CoursePanel.short > .heading { margin-top: 0; }
    CoursePanel.narrow > Label { padding: 0 1; }
    CoursePanel > ListView {
        height: 1fr;
        min-height: 2;
        margin: 1 0;
        background: #111e32;
        scrollbar-size-vertical: 1;
        scrollbar-background: #111e32;
        scrollbar-color: #37506c;
    }
    CoursePanel.short > ListView { margin: 0; }
    CoursePanel ListView > ListItem {
        padding: 0 1 0 2;
        color: #ecf3ff;
    }
    CoursePanel ListView > ListItem.-hovered { background: #192b43; }
    CoursePanel ListView > ListItem.-highlight,
    CoursePanel ListView:focus > ListItem.-highlight {
        padding: 0 1;
        border-left: tall #53dfc2;
        background: #192b43;
        color: #ecf3ff;
        text-style: bold;
    }
    CoursePanel .guide {
        text-align: center;
        background: #192b43;
        color: #a2b8d2;
    }
    """

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width < 56, "narrow")
        self.set_class(event.size.height < 16, "short")


class ExerciseItem(ListItem):
    DEFAULT_CSS = """
    ExerciseItem { height: auto; }
    ExerciseItem > Label { width: 100%; }
    """

    def __init__(self, exercise_id: str, label: str) -> None:
        super().__init__(Label(Text.from_markup(label)))
        self.exercise_id = exercise_id


def format_exercise_line(
    state: State,
    manifest: Manifest,
    exercise: Exercise,
    *,
    code_width: int = 0,
    difficulty_width: int = 0,
) -> str:
    """全局列表与课题子列表共用；锁定题一律隐藏标题和个人标记。"""
    code = escape(exercise.id) + " " * (code_width - cell_len(exercise.id))
    badge = " " * (difficulty_width + 2) if difficulty_width else ""
    if not state.is_unlocked(manifest, exercise):
        return f"[#a2b8d2]{symbols('🔒')} {code}  {badge}???[/]"
    if state.is_done(exercise.id):
        mark = symbols("[#53dfc2]✔[/]")
    elif exercise.id == state.current_id:
        mark = symbols("[#ffc474]▶[/]")
    else:
        mark = symbols("[#a2b8d2]·[/]")
    level = exercise.difficulty
    if level:
        color = _COLORS.get(level, "#a2b8d2")
        badge = f"[bold {color}]{escape(level)}[/]  " + " " * (
            difficulty_width - cell_len(level)
        )
    line = f"{mark}  [#87bfff]{code}[/]  {badge}{escape(exercise.title)}"
    if state.is_done(exercise.id) and exercise.id not in state.mistakes:
        line += f"  [#53dfc2]{state.mastery(exercise.id)}[/]"
    if exercise.id in state.favorites:
        line += symbols("  [#ffc474]★[/]")
    if exercise.id in state.mistakes:
        line += "  [#ffc474]错题[/]"
    return line


class ExerciseListModal(ModalScreen[str | None]):
    """选择后返回 exercise_id；按 Esc 返回 None。

    全局列表定位当前题，课题子列表定位该课题第一道未完成的题。
    """

    DEFAULT_CSS = """
    ExerciseListModal { align: center middle; background: #0b1322 85%; }
    ExerciseListModal #difficulty-tabs { text-align: center; }
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("tab", "filter_level(1)", "下一难度", priority=True),
        Binding("shift+tab", "filter_level(-1)", "上一难度", priority=True),
        ("escape", "cancel", "返回"),
    ]

    def __init__(self, app_ref: QiaomaApp, topic_id: str | None = None) -> None:
        super().__init__()
        self._app_ref = app_ref
        self.topic_id = topic_id
        self._filter = 0
        self._can_filter = topic_id is None and any(
            ex.difficulty in DIFFICULTIES for ex in app_ref.manifest.exercises
        )

    def _tabs(self) -> Text:
        tabs = Text()
        for i, name in enumerate(_FILTERS):
            color = _COLORS.get(name, "#53dfc2")
            style = f"bold #0b1322 on {color}" if i == self._filter else "#a2b8d2"
            if tabs:
                tabs.append("  ")
            tabs.append(f" {name} ", style)
        return tabs

    def _global_exercises(self, panel: CoursePanel) -> tuple[list[Exercise], int]:
        app = self._app_ref
        exercises = app.manifest.exercises
        if self._filter:
            level = _FILTERS[self._filter]
            exercises = [
                ex
                for ex in exercises
                if ex.difficulty == level and app.state.is_unlocked(app.manifest, ex)
            ]
            panel.border_title = f"{level} · 已解锁 {len(exercises)} 题"
        else:
            panel.border_title = f"全部题目 · {len(exercises)} 题"
        panel.set_class(len(exercises) <= 8, "topic-list")
        start = next(
            (i for i, ex in enumerate(exercises) if ex.id == app.state.current_id), 0
        )
        return exercises, start

    def _items(self, exercises: list[Exercise]) -> list[ListItem]:
        if not exercises:
            return [ListItem(Label("暂无可练习的题目。"), disabled=True)]
        app = self._app_ref
        code_width = max(cell_len(ex.id) for ex in exercises)
        difficulty_width = max(cell_len(ex.difficulty) for ex in exercises)
        return [
            ExerciseItem(
                ex.id,
                format_exercise_line(
                    app.state,
                    app.manifest,
                    ex,
                    code_width=code_width,
                    difficulty_width=difficulty_width,
                ),
            )
            for ex in exercises
        ]

    async def action_filter_level(self, step: int) -> None:
        if not self._can_filter:
            return
        self._filter = (self._filter + step) % len(_FILTERS)
        self.query_one("#difficulty-tabs", Label).update(self._tabs())
        exercises, start = self._global_exercises(self.query_one(CoursePanel))
        listing = self.query_one(ListView)
        await listing.clear()
        await listing.extend(self._items(exercises))
        listing.index = start if exercises else None

    def compose(self) -> ComposeResult:
        app = self._app_ref
        with CoursePanel() as panel:
            if self.topic_id is None:
                exercises, start = self._global_exercises(panel)
                if self._can_filter:
                    yield Label(self._tabs(), id="difficulty-tabs", classes="heading")
            else:
                topic = next(t for t in app.manifest.topics if t.id == self.topic_id)
                exercises = app.manifest.exercises_for(topic.id)
                done, total = app.state.topic_progress(app.manifest, topic.id)
                panel.border_title = f"{topic.track} · 已完成 {done}/{total} 题"
                panel.add_class("topic-list")
                heading = Text()
                heading.append(topic.name, style="bold #ecf3ff")
                if topic.description:
                    heading.append(f"\n{topic.description}", style="#a2b8d2")
                yield Label(heading, classes="heading")
                start = next(
                    (
                        i
                        for i, ex in enumerate(exercises)
                        if not app.state.is_done(ex.id)
                    ),
                    0,
                )
            yield ListView(*self._items(exercises), initial_index=start)
            switch = "[bold #53dfc2]Tab[/] 难度  " if self._can_filter else ""
            yield Label(
                f"{switch}[bold #53dfc2]{symbols('↑↓')}[/] 选题  [bold #53dfc2]Enter[/] 打开  "
                "[bold #53dfc2]Esc[/] 返回",
                classes="guide",
            )

    def on_mount(self) -> None:
        self.query_one(ListView).focus()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if not self._app_ref.accepts_choice(self) or not isinstance(
            event.item, ExerciseItem
        ):
            return
        app = self._app_ref
        exercise = app.manifest.exercise(event.item.exercise_id)
        message = app.state.lock_message(app.manifest, exercise)
        if message is not None:
            # 弹窗不关闭，学员才能看到提示
            self.notify(message, severity="error")
            return
        self.dismiss(event.item.exercise_id)

    def action_cancel(self) -> None:
        if self._app_ref.accepts_choice(self):
            self.dismiss(None)
