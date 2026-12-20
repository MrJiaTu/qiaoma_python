"""做题主界面：编辑、判题、分级提示与复习。"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from rich.cells import cell_len
from rich.style import Style
from rich.text import Text
from textual import work
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.events import Resize
from textual.screen import Screen
from textual.timer import Timer
from textual.widgets import Static, TextArea

from ..core.manifest import has_reference
from ..core.plan import GOALS, next_item
from ..core.reset import reset_exercise
from ..core.review import check_review, review_starter
from ..core.runner import CheckResult, has_not_done_marker, run_check
from ..widgets.cases import format_cases
from ..widgets.editor import PythonEditor
from ..widgets.progress import StudySummary
from .handbook import HandbookModal
from .learning import ReviewModal, StatsModal
from .plan import PlanModal
from .reference import ReferenceModal

if TYPE_CHECKING:
    from ..app import QiaomaApp

CHECK_DEBOUNCE_SECONDS = 2.0
ADVANCE_DELAY_SECONDS = 3.0


class TitleBar(Static):
    """顶部标题栏：课题、题目标题与学习进度。"""


class Shortcuts(Static):
    """按屏幕上显示的顺序列出快捷键，点击时调用相同的绑定动作。"""

    DEFAULT_CSS = """
    Shortcuts {
        height: auto;
        max-height: 2;
        background: #192b43;
        color: #ecf3ff;
        text-align: center;
        link-style: none;
        link-color: #87bfff;
        link-background-hover: #37506c;
    }
    """

    def on_resize(self, event: Resize) -> None:
        width = event.size.width
        wide = width >= 129
        two_rows = 75 <= width < 96
        bar = Text()
        for binding in ExerciseScreen.BINDINGS:
            if not isinstance(binding, Binding) or not (
                binding.show or (two_rows and binding.key != "f12")
            ):
                continue
            if two_rows and binding.key == "f10":
                bar.append("\n")
            elif bar:
                bar.append("  " if wide else " ")
            key = {
                "escape": "Esc",
                "ctrl+s": "Ctrl+S",
                "ctrl+g": "Ctrl+G",
                "ctrl+r": "Ctrl+R",
            }.get(binding.key, binding.key.upper())
            action = binding.action
            if "." not in action:
                action = "screen." + action
            click = {"@click": action}
            bar.append(
                f" {key} " if wide else key,
                Style(
                    color="#87bfff",
                    bgcolor="#0b1322" if wide else None,
                    bold=True,
                    meta=click,
                ),
            )
            label = "暂停" if binding.key == "f9" else binding.description
            bar.append(" " + label, Style(meta=click))
        self.update(bar)


class ResultPanel(Static):
    """判题结果面板。"""

    DEFAULT_CSS = """
    ResultPanel {
        height: auto;
        padding: 0 1;
        background: #111e32;
        border: round #37506c;
        border-title-color: #87bfff;
        border-subtitle-color: #a2b8d2;
    }
    ResultPanel.passed {
        border: round #53dfc2;
        border-title-color: #53dfc2;
        background: #0d2d32;
    }
    ResultPanel.failed {
        border: round #ff8e9e;
        border-title-color: #ff8e9e;
        background: #2b1e30;
    }
    ResultPanel.blocked {
        border: round #ffc474;
        border-title-color: #ffc474;
    }
    """

    def show_result(self, status: str, title: str, message: Text | str) -> None:
        self.set_classes(status)
        self.border_title = title
        self.border_subtitle = ""
        self.update(Text(message) if isinstance(message, str) else message)


class HintPanel(Static):
    """按 F1 逐条展示题目的提示。"""

    DEFAULT_CSS = """
    HintPanel {
        height: auto;
        padding: 0 1;
        border: round #87bfff;
        border-title-color: #87bfff;
        background: #192b43;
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
        Binding("f9", "hold", "暂停跳题", priority=True, show=False),
        Binding("f10", "handbook", "手册", priority=True),
        Binding("ctrl+g", "plan", "计划", priority=True),
        Binding("ctrl+r", "reference", "参考解答", priority=True, show=False),
        Binding("f12", "save_and_check", "检查", priority=True, show=False),
        Binding("ctrl+s", "save_and_check", "检查", priority=True),
        Binding("escape", "app.quit", "退出", priority=True),
    ]

    def __init__(
        self,
        app_ref: QiaomaApp,
        exercise_id: str,
        open_picker: bool = False,
        review_source: str | None = None,
        show_plan: bool = False,
        show_welcome: bool = False,
        start_plan: bool = False,
    ) -> None:
        super().__init__()
        self._app_ref = app_ref
        self.exercise_id = exercise_id
        self._open_picker = open_picker
        self._initial_review = review_source
        self._show_plan = show_plan
        self._show_welcome = show_welcome
        self._start_plan = start_plan
        self._plan_key: str | None = None
        self._review_source: str | None = None
        self._review_ids: list[str] = []
        self._hint_level = 0
        self._revision = 0
        self._dirty = False
        self._debounce_timer: Timer | None = None
        self._advance_timer: Timer | None = None
        self._next_id: str | None = None
        self._paused = False

    def compose(self) -> ComposeResult:
        yield TitleBar(id="title-bar")
        with Horizontal(id="work-area"):
            yield PythonEditor(
                show_line_numbers=True, tab_behavior="indent", id="editor"
            )
            yield StudySummary()
        with VerticalScroll(id="panels"):
            yield HintPanel(id="hints")
            yield ResultPanel(id="result")
        yield Shortcuts()

    def on_mount(self) -> None:
        if self._initial_review:
            self._start_review((self._initial_review, self.exercise_id))
        elif self._start_plan:
            self._load_plan_item()
        else:
            self.load_exercise(self.exercise_id, remember=not self._show_plan)
        if self._show_welcome:
            self.call_after_refresh(self._welcome)
        elif self._show_plan:
            self.call_after_refresh(self.action_plan)
        elif self._open_picker:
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

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width >= 108 and event.size.height >= 26, "wide")
        self._update_title()

    def on_screen_suspend(self) -> None:
        self._stop_timer()

    def on_screen_resume(self) -> None:
        self._schedule_advance()

    def _schedule_advance(self) -> None:
        if (
            self.app.screen is self
            and self._next_id is not None
            and not self._paused
            and self._advance_timer is None
        ):
            self._advance_timer = self.set_timer(ADVANCE_DELAY_SECONDS, self._advance)

    def _advance(self) -> None:
        self._advance_timer = None
        if self.app.screen is self and self._next_id is not None and not self._paused:
            if self._plan_key:
                self._load_plan_item()
            else:
                self.load_exercise(
                    self._next_id, review=self._review_source, queue=self._review_ids
                )

    def _stop_timer(self) -> None:
        if self._advance_timer is not None:
            self._advance_timer.stop()
            self._advance_timer = None

    def _cancel_advance(self) -> None:
        self._stop_timer()
        self._paused = False
        self._next_id = None

    def action_hold(self) -> None:
        """暂停时仍可查阅地图和统计，再按 F9 直接进入下一题。"""
        if self._next_id is None:
            return
        if self._paused:
            self._paused = False
            self._advance()
        else:
            self._stop_timer()
            self._paused = True
            self.result_panel.border_subtitle = "已暂停 · F9 进入下一题"

    def _cancel_pending(self) -> None:
        self._revision += 1
        self._cancel_advance()
        if self._debounce_timer is not None:
            self._debounce_timer.stop()
            self._debounce_timer = None

    @property
    def _is_copy(self) -> bool:
        return self._review_source == "due" or self._plan_key == "review"

    def load_exercise(
        self,
        exercise_id: str,
        *,
        review: str | None = None,
        queue: list[str] | None = None,
        plan: str | None = None,
        remember: bool = True,
    ) -> None:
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
        try:
            if review == "due" or plan == "review":
                source = review_starter(exercise)
            else:
                source = exercise.path(app.workspace).read_text(encoding="utf-8-sig")
        except (ValueError, OSError) as error:
            if not self.editor.text:
                self.app.exit(message=str(error))
            else:
                self.notify(str(error), severity="error")
            return
        self.exercise_id = exercise_id
        self._review_source = review
        self._review_ids = queue or []
        self._plan_key = plan
        if remember and not review and not self._is_copy:
            app.state.set_current(exercise_id)
            app.state.save()

        # 打开、切题、重置都不应执行学员代码或增加打卡次数。
        with self.editor.prevent(TextArea.Changed):
            self.editor.load_text(source)
        self.editor.border_title = Text(f"{exercise.id}.py")
        self.editor.focus()
        self._update_title()
        self.result_panel.show_result(
            "ready",
            "开始练习",
            "完成后删除「我还没做完」标记行。停笔 2 秒自动检查，也可按 Ctrl+S。"
            if has_not_done_marker(source)
            else "停笔 2 秒自动检查，也可按 Ctrl+S。",
        )
        if self._is_copy:
            self.result_panel.border_subtitle = "独立副本 · 离开即丢弃草稿，原答案不变"
        self._hint_level = 0
        self.hint_panel.display = False
        self.hint_panel.update("")

    def _update_title(self) -> None:
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        topic = next(t for t in app.manifest.topics if t.id == exercise.topic)
        stats = app.state.stats(app.manifest)
        level = f"{exercise.difficulty}  ·  " if exercise.difficulty else ""
        mode = "独立副本" if self._is_copy else "Python  ·  4 空格"
        self.editor.border_subtitle = Text(
            f"{level}{app.state.mastery(exercise.id)}  ·  {mode}"
        )
        title = Text()
        title.append(" >_ 敲码 ", "bold #0b1322 on #53dfc2")
        if self.size.width >= 66:
            title.append(f"  {topic.track}  /  {topic.name}  /", "#a2b8d2")
        title.append(f"  {exercise.title}", "bold #ecf3ff")
        if exercise.id in app.state.favorites:
            title.append("  ★", "#ffc474")
        if exercise.id in app.state.mistakes:
            title.append("  错题", "#ff8e9e")
        if self._plan_key:
            key = self._plan_key
            count = app.state.daily_counts()[key]
            target = app.state.daily_goals[key]
            self._append_mode(
                title, f"今日计划 · {GOALS[key]} {count}/{target}", "#87bfff"
            )
        elif self._review_source:
            name = ReviewModal.SOURCES[self._review_source]
            if self._review_source not in ("targeted", "due"):
                name += "复习"
            index = self._review_ids.index(exercise.id) + 1
            self._append_mode(
                title, f"{name} {index}/{len(self._review_ids)}", "#ffc474"
            )
        elif self.has_class("wide"):
            right = (
                f"第 {app.manifest.exercises_for(topic.id).index(exercise) + 1:02d} 题"
            )
            title.append(" " * max(2, self.size.width - title.cell_len - 11))
            title.append(right, "bold #87bfff")
        else:
            done, total = app.state.topic_progress(app.manifest, topic.id)
            title.append(f"\n 课题 {done}/{total}", "#53dfc2")
            title.append(f"   总进度 {stats.completed}/{stats.total}", "#a2b8d2")
            title.append(f"   连续 {stats.streak} 天", "#ffc474")
        self.query_one("#title-bar", TitleBar).update(title)
        if self.has_class("wide"):
            self.query_one(StudySummary).show_progress(
                app.manifest, app.state, stats, topic.id
            )

    def _append_mode(self, title: Text, mode: str, color: str) -> None:
        text = f"{mode}   F8 续学"
        gap = "   " if title.cell_len + cell_len(text) + 5 <= self.size.width else "\n "
        title.append(gap + text, f"bold {color}")

    # ---- 判题 ----

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        self._cancel_pending()
        if not self._dirty:
            self.result_panel.show_result(
                "ready", "编辑中", "停笔 2 秒自动检查  ·  Ctrl+S 立即检查"
            )
        self._dirty = True
        self._debounce_timer = self.set_timer(
            CHECK_DEBOUNCE_SECONDS, self.action_save_and_check
        )

    def action_save_and_check(self) -> None:
        self._cancel_pending()
        self.save_edits()
        self.result_panel.show_result("ready", "检查中", "正在运行你的代码…")
        draft = self.editor.text if self._is_copy else None
        self._run_check_worker(self.exercise_id, self._revision, draft)

    def save_edits(self) -> None:
        if not self._dirty:
            return
        if self._is_copy:
            self._dirty = False
            return
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        exercise.path(app.workspace).write_text(self.editor.text, encoding="utf-8")
        self._dirty = False

    @work(thread=True, exclusive=True, group="check")
    def _run_check_worker(
        self, exercise_id: str, revision: int, draft: str | None
    ) -> None:
        app = self._app_ref
        exercise = app.manifest.exercise(exercise_id)
        result = (
            check_review(app.workspace, exercise, draft)
            if draft is not None
            else run_check(app.workspace, exercise)
        )
        self.app.call_from_thread(self._apply_result, revision, result)

    def _apply_result(self, revision: int, result: CheckResult) -> None:
        # 同一题重新编辑或切走再回来时，旧的判题结果也已失效。
        if revision != self._revision:
            return
        app = self._app_ref
        badges = []
        was_done = corrected = False
        if result.counts_as_attempt:
            app.refresh_state()
            before = app.state.stats(app.manifest).achievements
            was_done = app.state.is_done(self.exercise_id)
            corrected = self.exercise_id in app.state.mistakes
            app.state.record_result(
                self.exercise_id,
                result.status,
                review=self._is_copy,
                difficulty=app.manifest.exercise(self.exercise_id).difficulty,
            )
            app.state.save()
            self._update_title()
            badges = [
                name
                for name in app.state.stats(app.manifest).achievements
                if name not in before
            ]

        if result.passed:
            self._show_success(result, was_done, corrected, badges)
        else:
            self._show_problem(result, badges)
        self.query_one("#panels", VerticalScroll).scroll_end(animate=False)

    def _show_problem(self, result: CheckResult, badges: list[str]) -> None:
        if result.internal_error:
            heading = "检查异常 · 不计入学习记录"
        elif result.status == "blocked":
            heading = "等待完成 · 尚未运行"
        else:
            heading = "再试一次 · 已记入错题本"
        problem, _, advice = result.message.partition("\n")
        message = format_cases(result) if result.cases else Text()
        if message:
            message.append("\n")
        message.append(problem, "not bold")
        if advice:
            message.append("\n建议  ", "bold #87bfff")
            message.append(advice)
        for badge in badges:
            message.append(f"\n★  解锁成就 · {badge}", "bold #ffc474")
        self.result_panel.show_result(result.status, heading, message)

    def _show_success(
        self, result: CheckResult, was_done: bool, corrected: bool, badges: list[str]
    ) -> None:
        app = self._app_ref
        stats = app.state.stats(app.manifest)
        exercise = app.manifest.exercise(self.exercise_id)
        done, total = app.state.topic_progress(app.manifest, exercise.topic)
        heading = "再次通过" if was_done else "首次通过"
        if corrected:
            heading = "错题订正"
        if done == total and not was_done:
            heading = "课题通关"
        if (
            stats.completed == stats.total
            and not self._review_source
            and not self._is_copy
        ):
            heading = "全课通关"
        message = Text()
        message.append("✓ 全部检查通过", "bold #53dfc2")
        message.append(
            f"   课题 {done}/{total}   总进度 {stats.completed}/{stats.total}"
        )
        if corrected:
            message.append("   已移出错题本", "#53dfc2")
        if result.cases:
            message.append("\n")
            message.append_text(format_cases(result))
        due = app.state.due_date(self.exercise_id)
        mastery = app.state.mastery(self.exercise_id)
        message.append(f"\n{mastery}   ·   下次复习 {due or '待安排'}", "#87bfff")
        if badges:
            message.append("\n★ 解锁成就   " + "  ·  ".join(badges), "bold #ffc474")

        if self._plan_key:
            item = next_item(app.state, app.manifest)
            if item:
                self._next_id = item[1].id
            else:
                counts = app.state.daily_counts()
                met = all(
                    counts[key] >= goal for key, goal in app.state.daily_goals.items()
                )
                tip = "今日计划已完成！" if met else "当前没有可安排的题目。"
                message.append(
                    f"\n{tip}  Ctrl+G 查看计划  ·  F4 自由选课", "bold #87bfff"
                )
        elif self._review_source:
            index = self._review_ids.index(self.exercise_id)
            if index + 1 == len(self._review_ids):
                message.append(
                    "\n本轮复习完成！F7 再选一组  ·  F8 继续课程", "bold #87bfff"
                )
            else:
                self._next_id = self._review_ids[index + 1]
        elif stats.completed == stats.total:
            message.append(
                f"\n恭喜毕业！累计学习 {stats.active_days} 天，最长连续打卡 {stats.best_streak} 天。"
            )
            message.append("\nF4 回顾课程  ·  F5 查看成就  ·  F7 复习", "bold #87bfff")
        else:
            next_ex = app.state.next_after(self.exercise_id, app.manifest)
            if next_ex is None or not app.state.is_unlocked(app.manifest, next_ex):
                next_ex = app.state.first_pending(app.manifest)
            if next_ex is not None:
                self._next_id = next_ex.id

        if self._next_id:
            target = app.manifest.exercise(self._next_id)
            message.append("\n→ 下一题     ", "bold #87bfff")
            message.append(target.title or target.id)
        self.result_panel.show_result("passed", f"✓  {heading}", message)
        if self._next_id:
            self.result_panel.border_subtitle = "即将自动跳转 · F9 暂停"
            self._schedule_advance()

    # ---- 快捷键动作 ----

    def action_toggle_hint(self) -> None:
        exercise = self._app_ref.manifest.exercise(self.exercise_id)
        hints = exercise.hints
        if not hints:
            self.notify("这道题没有提示。")
            return
        # 连按 F1 只在两层提示间切换、收起。展示解答需要单独按键。
        self._hint_level = (self._hint_level + 1) % (len(hints) + 1)
        self.hint_panel.display = self._hint_level > 0
        if not self._hint_level:
            return
        self._record_help(min(self._hint_level, 2))
        action = "下一条" if self._hint_level < len(hints) else "收起"
        if len(hints) == 2 and has_reference(exercise):
            label = "想一想" if self._hint_level == 1 else "知识点"
            self.hint_panel.border_title = (
                f"{self._hint_level} / 3   {label}  ·  F1 {action}"
            )
            self.hint_panel.border_subtitle = (
                "Ctrl+R 查看参考解答" if self._hint_level == 2 else ""
            )
        else:
            self.hint_panel.border_title = (
                f"提示 {self._hint_level}/{len(hints)} · F1 {action}"
            )
            self.hint_panel.border_subtitle = ""
        self.hint_panel.update(Text(hints[self._hint_level - 1]))
        self.query_one("#panels", VerticalScroll).scroll_home(animate=False)

    def _record_help(self, level: int) -> None:
        state = self._app_ref.refresh_state()
        state.record_help(self.exercise_id, level)
        state.save()

    def action_reference(self) -> None:
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        message = app.refresh_state().lock_message(app.manifest, exercise)
        if message:
            self.notify(message, severity="error")
        elif not has_reference(exercise):
            self.notify("该题没有内置参考解答。")
        else:
            self._record_help(3)
            self.app.push_screen(ReferenceModal(exercise))

    def action_reset(self) -> None:
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        if not self._is_copy:
            reset_exercise(app.workspace, exercise)
        self._dirty = False
        self.load_exercise(
            self.exercise_id,
            review=self._review_source,
            queue=self._review_ids,
            plan=self._plan_key,
        )
        self.notify("已重置为原始题目。")

    def action_favorite(self) -> None:
        state = self._app_ref.refresh_state()
        added = state.toggle_favorite(self.exercise_id)
        state.save()
        self._update_title()
        self.notify("已收藏 · F7 查看收藏夹" if added else "已取消收藏")

    def action_handbook(self) -> None:
        topic = self._app_ref.manifest.exercise(self.exercise_id).topic
        self.app.push_screen(HandbookModal(topic))

    def _welcome(self) -> None:
        from .welcome import WelcomeModal

        self.app.push_screen(WelcomeModal(), self._on_welcome)

    def _on_welcome(self, choice: str | None) -> None:
        state = self._app_ref.refresh_state()
        if not state.welcome_seen:
            state.welcome_seen = True
            state.save()
        if choice == "map":
            self.action_topic_picker()
        elif choice == "start":
            self.action_resume_course()
        else:
            self.action_plan()

    def action_plan(self) -> None:
        self.app.push_screen(PlanModal(self._app_ref), self._on_plan)

    def _on_plan(self, choice: str | None) -> None:
        if choice == "start":
            self._load_plan_item()
        elif choice == "map":
            self.action_topic_picker()
        elif choice == "stats":
            self.action_stats()

    def _load_plan_item(self) -> None:
        app = self._app_ref
        item = next_item(app.refresh_state(), app.manifest)
        if not item:
            self._cancel_advance()
            if not self.editor.text:
                self.load_exercise(self.exercise_id, remember=False)
            self.action_plan()
            return
        key, exercise = item
        if self._plan_key == key and self.exercise_id == exercise.id:
            return  # 查看计划后继续编辑当前副本。
        self.load_exercise(exercise.id, plan=key)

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
        self.load_exercise(
            exercise_id, review=source, queue=ids[ids.index(exercise_id) :]
        )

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
