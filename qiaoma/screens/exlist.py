"""题目列表弹窗：F3 的全局列表，或 F4 选定课题后的子列表。"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from rich.markup import escape
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import BindingType
from textual.containers import Vertical
from textual.events import Resize
from textual.screen import ModalScreen
from textual.widgets import Label, ListItem, ListView

if TYPE_CHECKING:  # pragma: no cover
    from ..app import QiaomaApp
    from ..core.manifest import Exercise, Manifest
    from ..core.state import State


class CoursePanel(Vertical):
    """课程地图与题目列表共用的弹窗布局。"""

    DEFAULT_CSS = """
    CoursePanel {
        width: 96%;
        max-width: 76;
        height: 90%;
        max-height: 36;
        border: round $accent;
        background: $surface;
    }
    CoursePanel > Label { width: 100%; padding: 0 1; }
    CoursePanel > ListView {
        height: 1fr;
        min-height: 2;
        margin: 1 0;
        scrollbar-size-vertical: 1;
    }
    CoursePanel.short > ListView { margin: 0; }
    CoursePanel ListItem { padding: 0 1; }
    CoursePanel .guide { text-align: center; background: $boost; }
    """

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width < 56, "narrow")
        self.set_class(event.size.height < 16, "short")


class ExerciseItem(ListItem):
    def __init__(self, exercise_id: str, label: str) -> None:
        super().__init__(Label(Text.from_markup(label)))
        self.exercise_id = exercise_id


def format_exercise_line(state: State, manifest: Manifest, exercise: Exercise) -> str:
    """全局列表与课题子列表共用；锁定题一律隐藏标题和个人标记。"""
    code = escape(exercise.id)
    if not state.is_unlocked(manifest, exercise):
        return f"[dim]🔒 {code} ???[/dim]"
    if state.is_done(exercise.id):
        mark = "[green]✔[/green]"
    elif exercise.id == state.current_id:
        mark = "[yellow]▶[/yellow]"
    else:
        mark = "[dim]·[/dim]"
    line = f"{mark} {code} {escape(exercise.title)}"
    if exercise.id in state.favorites:
        line += "  [yellow]★[/yellow]"
    if exercise.id in state.mistakes:
        line += "  [red]错题[/red]"
    return line


class ExerciseListModal(ModalScreen[str | None]):
    """选择后返回 exercise_id；按 Esc 返回 None。

    全局列表定位当前题，课题子列表定位该课题第一道未完成的题。
    """

    DEFAULT_CSS = """
    ExerciseListModal { align: center middle; }
    """

    BINDINGS: ClassVar[list[BindingType]] = [("escape", "cancel", "返回")]

    def __init__(self, app_ref: QiaomaApp, topic_id: str | None = None) -> None:
        super().__init__()
        self._app_ref = app_ref
        self.topic_id = topic_id

    def compose(self) -> ComposeResult:
        app = self._app_ref
        with CoursePanel() as panel:
            if self.topic_id is None:
                exercises = app.manifest.exercises
                panel.border_title = f"全部题目 · {len(exercises)} 题"
                start = next(
                    (
                        i
                        for i, ex in enumerate(exercises)
                        if ex.id == app.state.current_id
                    ),
                    0,
                )
            else:
                topic = next(t for t in app.manifest.topics if t.id == self.topic_id)
                exercises = app.manifest.exercises_for(topic.id)
                done, total = app.state.topic_progress(app.manifest, topic.id)
                panel.border_title = f"{topic.track} · 已完成 {done}/{total} 题"
                heading = Text(topic.name, style="bold")
                if topic.description:
                    heading.append(f"\n{topic.description}", style="dim")
                yield Label(heading)
                start = next(
                    (
                        i
                        for i, ex in enumerate(exercises)
                        if not app.state.is_done(ex.id)
                    ),
                    0,
                )
            items = [
                ExerciseItem(ex.id, format_exercise_line(app.state, app.manifest, ex))
                for ex in exercises
            ]
            yield ListView(*items, initial_index=start)
            yield Label("↑↓ 选题  Enter 打开  Esc 返回", classes="guide")

    def on_mount(self) -> None:
        self.query_one(ListView).focus()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if not isinstance(event.item, ExerciseItem):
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
        self.dismiss(None)
