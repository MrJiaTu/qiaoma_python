"""做题主界面：编辑、判题、分级提示与复习。"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from rich.text import Text
from textual import work
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.timer import Timer
from textual.widgets import Footer, Static, TextArea

from ..core.reset import reset_exercise
from ..core.runner import CheckResult, run_check
from .learning import ReviewModal, StatsModal

if TYPE_CHECKING:
    from ..app import QiaomaApp

CHECK_DEBOUNCE_SECONDS = 2.0
ADVANCE_DELAY_SECONDS = 1.2


class TitleBar(Static):
    """顶部标题栏：课题、题目标题与学习进度。"""


class ResultPanel(Static):
    """判题结果面板。"""

    DEFAULT_CSS = """
    ResultPanel {
        height: auto;
        padding: 0 1;
        border: round $primary;
    }
    ResultPanel.passed { border: round $success; }
    ResultPanel.failed { border: round $error; }
    ResultPanel.blocked { border: round $warning; }
    """

    def show_result(self, status: str, message: str) -> None:
        self.remove_class("passed", "failed", "blocked")
        self.add_class(status)
        self.update(Text(message))


class HintPanel(Static):
    """按 F1 逐条展示题目的提示。"""

    DEFAULT_CSS = """
    HintPanel {
        height: auto;
        padding: 0 1;
        border: round $accent;
        display: none;
    }
    """


class ExerciseScreen(Screen):
    """普通学习按课程前进；复习按所选清单前进，不改写续学位置。"""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("f1", "toggle_hint", "提示", priority=True),
        Binding("f2", "reset", "重置", priority=True),
        Binding("f3", "exercise_list", "题目", priority=True),
        Binding("f4", "topic_picker", "地图", priority=True),
        Binding("f5", "stats", "统计", priority=True),
        Binding("f6", "favorite", "收藏", priority=True),
        Binding("f7", "review", "复习", priority=True),
        Binding("f8", "resume_course", "续学", show=False),
        Binding("ctrl+s", "save_and_check", "检查", priority=True),
        Binding("escape", "app.quit", "退出", priority=True),
    ]

    def __init__(
        self,
        app_ref: QiaomaApp,
        exercise_id: str,
        open_picker: bool = False,
        review_source: str | None = None,
    ) -> None:
        super().__init__()
        self._app_ref = app_ref
        self.exercise_id = exercise_id
        self._open_picker = open_picker
        self._review_source = review_source
        self._review_ids: list[str] = []
        self._hint_level = 0
        self._revision = 0
        self._dirty = False
        self._debounce_timer: Timer | None = None
        self._advance_timer: Timer | None = None
        self._next_id: str | None = None

    def compose(self) -> ComposeResult:
        yield TitleBar(id="title-bar")
        yield TextArea(
            language="python",
            show_line_numbers=True,
            tab_behavior="indent",
            id="editor",
        )
        with VerticalScroll(id="panels"):
            yield HintPanel(id="hints")
            yield ResultPanel(id="result")
        footer = Footer()
        footer.compact = True
        footer.show_command_palette = False
        yield footer

    def on_mount(self) -> None:
        if self._review_source:
            self._start_review((self._review_source, self.exercise_id))
        else:
            self.load_exercise(self.exercise_id)
        if self._open_picker:
            self.call_after_refresh(self.action_topic_picker)

    @property
    def editor(self) -> TextArea:
        return self.query_one("#editor", TextArea)

    @property
    def result_panel(self) -> ResultPanel:
        return self.query_one("#result", ResultPanel)

    @property
    def hint_panel(self) -> HintPanel:
        return self.query_one("#hints", HintPanel)

    def on_screen_resume(self) -> None:
        self._schedule_advance()

    def _schedule_advance(self) -> None:
        if (
            self.app.screen is self
            and self._next_id is not None
            and self._advance_timer is None
        ):
            self._advance_timer = self.set_timer(ADVANCE_DELAY_SECONDS, self._advance)

    def _advance(self) -> None:
        self._advance_timer = None
        if self.app.screen is self and self._next_id is not None:
            self.load_exercise(self._next_id, reviewing=bool(self._review_source))

    def _cancel_advance(self) -> None:
        self._next_id = None
        if self._advance_timer is not None:
            self._advance_timer.stop()
            self._advance_timer = None

    def _cancel_pending(self) -> None:
        self._revision += 1
        self._cancel_advance()
        if self._debounce_timer is not None:
            self._debounce_timer.stop()
            self._debounce_timer = None

    def load_exercise(self, exercise_id: str, *, reviewing: bool = False) -> None:
        app = self._app_ref
        exercise = app.manifest.exercise(exercise_id)
        app.refresh_state()
        message = app.state.lock_message(app.manifest, exercise)
        if message is not None:
            self._cancel_advance()
            self.notify(message, severity="error")
            return

        self._cancel_pending()
        self.save_edits()
        self.exercise_id = exercise_id
        if not reviewing:
            self._review_source = None
            self._review_ids = []
            app.state.set_current(exercise_id)
            app.state.save()

        source = exercise.path(app.workspace).read_text(encoding="utf-8")
        # 打开、切题、重置都不应执行学员代码或增加打卡次数。
        with self.editor.prevent(TextArea.Changed):
            self.editor.load_text(source)
        self.editor.focus()
        self._update_title()
        self.result_panel.show_result(
            "ready",
            "修复代码后删除「我还没做完」标记行 · 停顿 2 秒自动检查 · Ctrl+S 立即检查",
        )
        self._hint_level = 0
        self.hint_panel.display = False
        self.hint_panel.update("")

    def _update_title(self) -> None:
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        topic = next(t for t in app.manifest.topics if t.id == exercise.topic)
        done, total = app.state.topic_progress(app.manifest, topic.id)
        stats = app.state.stats(app.manifest)
        title = Text(f"{topic.track} · {topic.name}   ", style="bold")
        title.append(f"{exercise.id}  {exercise.title}", "cyan")
        if exercise.id in app.state.favorites:
            title.append("  ★", "yellow")
        if exercise.id in app.state.mistakes:
            title.append("  错题", "red")
        title.append("\n")
        if self._review_source:
            name = ReviewModal.SOURCES[self._review_source]
            index = self._review_ids.index(exercise.id) + 1
            title.append(
                f"{name}复习 {index}/{len(self._review_ids)}   F8 续学   ", "yellow"
            )
        else:
            title.append(f"课题 {done}/{total}   ", "dim")
        title.append(
            f"总进度 {stats.completed}/{stats.total}   连续打卡 {stats.streak} 天",
            "dim",
        )
        self.query_one("#title-bar", TitleBar).update(title)

    # ---- 判题 ----

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        self._cancel_pending()
        self._dirty = True
        self._debounce_timer = self.set_timer(
            CHECK_DEBOUNCE_SECONDS, self.action_save_and_check
        )

    def action_save_and_check(self) -> None:
        self._cancel_pending()
        self.save_edits()
        self.result_panel.show_result("blocked", "正在检查……")
        self._run_check_worker(self.exercise_id, self._revision)

    def save_edits(self) -> None:
        if not self._dirty:
            return
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        exercise.path(app.workspace).write_text(self.editor.text, encoding="utf-8")
        self._dirty = False

    @work(thread=True, exclusive=True, group="check")
    def _run_check_worker(self, exercise_id: str, revision: int) -> None:
        app = self._app_ref
        result = run_check(app.workspace, app.manifest.exercise(exercise_id))
        self.app.call_from_thread(self._apply_result, revision, result)

    def _apply_result(self, revision: int, result: CheckResult) -> None:
        # 同一题重新编辑或切走再回来时，旧的判题结果也已失效。
        if revision != self._revision:
            return
        app = self._app_ref
        if result.counts_as_attempt:
            app.refresh_state()
            before = app.state.stats(app.manifest).achievements
            app.state.record_result(self.exercise_id, result.status)
            app.state.save()
            self._update_title()
            for name in app.state.stats(app.manifest).achievements:
                if name not in before:
                    self.notify(f"解锁成就 · {name}")

        if not result.passed:
            self.result_panel.show_result(result.status, result.message)
            return
        self.result_panel.show_result("passed", f"✔ {result.message}")
        if self._review_source:
            index = self._review_ids.index(self.exercise_id)
            if index + 1 == len(self._review_ids):
                self.result_panel.show_result(
                    "passed", "✔ 本轮复习完成！F7 再选一组 · F8 继续课程"
                )
                return
            target = self._review_ids[index + 1]
        else:
            next_ex = app.state.next_after(self.exercise_id, app.manifest)
            if next_ex is None or not app.state.is_unlocked(app.manifest, next_ex):
                next_ex = app.state.first_pending(app.manifest)
            if next_ex is None:
                self.notify("所有题目已完成，恭喜毕业！")
                return
            target = next_ex.id
        self._next_id = target
        self._schedule_advance()

    # ---- 快捷键动作 ----

    def action_toggle_hint(self) -> None:
        hints = self._app_ref.manifest.exercise(self.exercise_id).hints
        if not hints:
            self.notify("这道题没有提示。")
            return
        self._hint_level = (self._hint_level + 1) % (len(hints) + 1)
        self.hint_panel.display = self._hint_level > 0
        if self._hint_level:
            action = "下一条" if self._hint_level < len(hints) else "收起"
            self.hint_panel.border_title = (
                f"提示 {self._hint_level}/{len(hints)} · F1 {action}"
            )
            self.hint_panel.update(Text(hints[self._hint_level - 1]))
            self.query_one("#panels", VerticalScroll).scroll_home(animate=False)

    def action_reset(self) -> None:
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        reset_exercise(app.workspace, exercise)
        self._dirty = False
        self.load_exercise(self.exercise_id, reviewing=bool(self._review_source))
        self.notify("已重置为原始题目。")

    def action_favorite(self) -> None:
        state = self._app_ref.refresh_state()
        added = state.toggle_favorite(self.exercise_id)
        state.save()
        self._update_title()
        self.notify("已收藏 · F7 查看收藏夹" if added else "已取消收藏")

    def action_stats(self) -> None:
        self._app_ref.refresh_state()
        self.app.push_screen(StatsModal(self._app_ref))

    def action_review(self) -> None:
        self._app_ref.refresh_state()
        self.app.push_screen(ReviewModal(self._app_ref), self._start_review)

    def _start_review(self, choice: tuple[str, str] | None) -> None:
        if not choice:
            return
        source, exercise_id = choice
        app = self._app_ref
        ids = [
            ex.id for ex in app.refresh_state().review_exercises(app.manifest, source)
        ]
        if exercise_id not in ids:
            self.notify("这道题已不在复习列表中。")
            return
        # 固定本轮顺序，避免通过后从错题本移出导致跳题。
        self._review_source = source
        self._review_ids = ids[ids.index(exercise_id) :]
        self.load_exercise(exercise_id, reviewing=True)

    def action_resume_course(self) -> None:
        app = self._app_ref
        app.refresh_state()
        target = app.state.resume_exercise(app.manifest)
        if target is not None:
            self.load_exercise(target.id)
        else:
            self.action_topic_picker()

    def _on_picked(self, exercise_id: str | None) -> None:
        if exercise_id:
            self.load_exercise(exercise_id)

    def action_exercise_list(self) -> None:
        from .exlist import ExerciseListModal

        self._app_ref.refresh_state()
        self.app.push_screen(ExerciseListModal(self._app_ref), self._on_picked)

    def action_topic_picker(self) -> None:
        from .picker import TopicPickerScreen

        self._app_ref.refresh_state()
        self.app.push_screen(TopicPickerScreen(self._app_ref), self._on_picked)
