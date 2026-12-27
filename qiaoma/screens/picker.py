"""课程地图：按轨道跳转，预览课题，进入课题的题目列表。"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from rich.cells import cell_len
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import BindingType
from textual.events import Resize
from textual.screen import ModalScreen
from textual.widgets import Label, ListItem, ListView

from ..core.display import symbols
from .exlist import CoursePanel, ExerciseListModal

if TYPE_CHECKING:  # pragma: no cover
    from ..app import QiaomaApp
    from ..core.manifest import Topic


class TopicItem(ListItem):
    DEFAULT_CSS = """
    TopicItem { layout: horizontal; }
    TopicItem .name { width: 1fr; }
    TopicItem .count { color: #a2b8d2; }
    """

    def __init__(self, topic: Topic, done: int, total: int, current: bool) -> None:
        self.topic_id = topic.id
        name = Text()
        if total and done == total:
            name.append(symbols("✔"), style="#53dfc2")
        elif current:
            name.append(symbols("▶"), style="#ffc474")
        else:
            name.append(symbols("·"), style="#a2b8d2")
        name.append(f"  {topic.track}  ", style="#87bfff")
        name.append(topic.name, style="bold" if current else "")
        filled = 10 * done // total if total else 0
        meter = Text("  ")
        meter.append(symbols("━") * filled, style="bold #53dfc2")
        meter.append(symbols("─") * (10 - filled), style="#37506c")
        super().__init__(
            Label(name, classes="name"),
            Label(f" {done}/{total}", classes="count"),
            Label(meter, classes="meter"),
        )


class TopicPickerScreen(ModalScreen[str | None]):
    """按回车先进入子列表，子列表选定后返回 exercise_id。"""

    DEFAULT_CSS = """
    TopicPickerScreen { align: center middle; background: #0b1322 85%; }
    TopicPickerScreen #tracks { text-align: center; }
    TopicPickerScreen CoursePanel.narrow .meter { display: none; }
    TopicPickerScreen CoursePanel.narrow #preview { height: 2; }
    TopicPickerScreen #preview { color: #a2b8d2; margin-bottom: 1; }
    TopicPickerScreen CoursePanel.short #preview { margin-bottom: 0; }
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        ("left", "track(-1)", "上一轨道"),
        ("right", "track(1)", "下一轨道"),
        ("escape", "cancel", "返回"),
    ]

    def __init__(self, app_ref: QiaomaApp) -> None:
        super().__init__()
        self._app_ref = app_ref
        self._choosing = False
        self._track_progress: dict[str, tuple[int, int]] = {}

    def compose(self) -> ComposeResult:
        app = self._app_ref
        items = []
        self._track_progress.clear()
        current_topic = next(
            (
                ex.topic
                for ex in app.manifest.exercises
                if ex.id == app.state.current_id
            ),
            None,
        )
        start = 0
        for index, topic in enumerate(app.manifest.topics):
            done, total = app.state.topic_progress(app.manifest, topic.id)
            track_done, track_total = self._track_progress.get(topic.track, (0, 0))
            self._track_progress[topic.track] = (track_done + done, track_total + total)
            if topic.id == current_topic:
                start = index
            items.append(TopicItem(topic, done, total, topic.id == current_topic))

        completed = sum(done for done, _ in self._track_progress.values())
        with CoursePanel() as panel:
            panel.border_title = (
                f"课程地图 · 已完成 {completed}/{len(app.manifest.exercises)} 题"
            )
            yield Label(id="tracks", classes="heading")
            yield ListView(*items, initial_index=start)
            yield Label(id="preview")
            yield Label(
                classes="guide",
                id="map-keys",
            )

    def on_mount(self) -> None:
        self.query_one(ListView).focus()

    def on_resize(self, event: Resize) -> None:
        self.call_after_refresh(self._update_tracks)

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        index = event.list_view.index
        if index is None:
            return
        topic = self._app_ref.manifest.topics[index]
        self.query_one("#preview", Label).update(Text(topic.description))
        self._update_tracks()

    def _update_tracks(self) -> None:
        """窄窗口以整条轨道为单位换行，轨道名和进度始终相邻。"""
        index = self.query_one(ListView).index
        if index is None:
            return
        topic = self._app_ref.manifest.topics[index]
        label = self.query_one("#tracks", Label)
        self.query_one("#map-keys", Label).update(
            symbols("←→轨道 ↑↓课题 Enter选题 Esc返回")
            if label.content_size.width < 40
            else symbols(
                "[bold #53dfc2]←→[/] 轨道  [bold #53dfc2]↑↓[/] 课题  [bold #53dfc2]Enter[/] 选题  [bold #53dfc2]Esc[/] 返回"
            )
        )
        tracks = Text()
        used = 0
        for track, (done, total) in self._track_progress.items():
            item = f" {track} {done}/{total} "
            if used and used + 1 + cell_len(item) > label.content_size.width:
                tracks.append("\n")
                used = 0
            elif used:
                tracks.append(" ")
                used += 1
            style = "bold #0b1322 on #53dfc2" if track == topic.track else "#a2b8d2"
            tracks.append(item, style=style)
            used += cell_len(item)
        label.update(tracks)

    def action_track(self, step: int) -> None:
        """沿清单中轨道首次出现的顺序循环，跳到目标轨道的首门课。"""
        listing = self.query_one(ListView)
        tracks = list(self._track_progress)
        if listing.index is None or len(tracks) < 2:
            return
        topics = self._app_ref.manifest.topics
        current = tracks.index(topics[listing.index].track)
        target = tracks[(current + step) % len(tracks)]
        listing.index = next(
            i for i, topic in enumerate(topics) if topic.track == target
        )
        # 给当前轨道的后续课题留出空间，避免它们全部藏在窗口下方。
        if listing.highlighted_child:
            listing.scroll_to_center(listing.highlighted_child, animate=False)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if (
            self._choosing
            or not self._app_ref.accepts_choice(self)
            or not isinstance(event.item, TopicItem)
        ):
            return
        # 两次 Enter 可能在同一帧到达。等子列表返回后，地图才接受下一次选择。
        self._choosing = True
        self.app.push_screen(
            ExerciseListModal(self._app_ref, topic_id=event.item.topic_id),
            self._on_exercise_chosen,
        )

    def _on_exercise_chosen(self, exercise_id: str | None) -> None:
        self._choosing = False
        if exercise_id is not None and self._app_ref.accepts_choice(self):
            self.dismiss(exercise_id)
        # None = 子列表按了 Esc，留在课题列表让用户换一门

    def action_cancel(self) -> None:
        if not self._choosing and self._app_ref.accepts_choice(self):
            self.dismiss(None)
