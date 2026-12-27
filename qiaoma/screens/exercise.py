"""做题主界面：编辑、判题、分级提示与复习。"""

from __future__ import annotations

from codecs import BOM_UTF8
from datetime import date
from typing import TYPE_CHECKING, ClassVar

from rich.cells import cell_len
from rich.text import Text
from textual import work
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.events import Resize
from textual.screen import Screen
from textual.timer import Timer
from textual.widgets import Static, TextArea

from ..core.display import symbols
from ..core.manifest import has_reference
from ..core.pathway import position
from ..core.plan import GOALS, next_item
from ..core.reset import AnswerChanged, replace_answer, reset_exercise, save_draft
from ..core.review import REVIEW_SOURCES, check_review, review_starter, review_status
from ..core.runner import CheckResult, has_not_done_marker, run_check
from ..widgets import ime
from ..widgets.cases import format_cases
from ..widgets.editor import PythonEditor
from ..widgets.progress import StudySummary
from .keys import KeysModal, shortcut_bar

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
        self.update(shortcut_bar(ExerciseScreen.BINDINGS, event.size.width))


class ResultPanel(Static):
    """判题结果面板。"""

    _instructions: tuple[bool, bool] | None = None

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
        self._instructions = None
        self.set_classes(status)
        self.border_title = title
        self.border_subtitle = ""
        self.update(Text(message) if isinstance(message, str) else message)

    def show_instructions(self, *, marked: bool, review: bool) -> None:
        self.show_result("ready", "开始练习", "")
        self._instructions = marked, review
        self._layout_instructions(self.size.width or self.app.size.width - 5)

    def on_resize(self) -> None:
        self._layout_instructions(self.size.width)

    def _layout_instructions(self, width: int) -> None:
        if self._instructions is None:
            return
        marked, review = self._instructions
        tip = "停笔 2 秒自动检查，也可按 Ctrl+S。"
        if marked:
            tip = "完成后删除「我还没做完」标记行。" + tip
        if cell_len(tip) > width:
            tip = (
                "改好后删掉「我还没做完」行\n" if marked else ""
            ) + "停笔 2 秒或 Ctrl+S 检查"
        if review:
            extra = "F10 查手册不计求助。F1 提示、Ctrl+R 解答计求助。"
            if cell_len(extra) > width:
                extra = "F1、Ctrl+R 计求助  F10 不计"
            tip += "\n" + extra
            subtitle = "独立副本 · 离开即丢弃草稿，原答案不变"
            self.border_subtitle = (
                subtitle
                if cell_len(subtitle) <= width - 2
                else "离开丢弃副本，原答案不变"
            )
        self.update(Text(tip))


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
        Binding("f11", "keys", "按键", priority=True),
        Binding("ctrl+o", "keys", "按键", priority=True, show=False),
        Binding("ctrl+g", "plan", "计划", priority=True),
        Binding("ctrl+b", "backup", "备份", priority=True),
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
        self._saved_text = ""
        self._pause_checks = False
        self._disk_version: bytes | None = None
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
        if event.size.width < 72:
            self.call_after_refresh(self._focus_prompt)

    def _focus_prompt(self) -> None:
        """窄屏先显示任务说明。仅调整初始视口，不折叠源码或抢走正在编辑的光标。"""
        # 窗口刚打开就退出时，上一帧的回调可能在编辑器卸载后才到达。
        editor = next(iter(self.query(PythonEditor)), None)
        if (
            editor is None
            or self.size.width >= 72
            or self._dirty
            or editor.cursor_location != (0, 0)
            or editor.scroll_y
            or editor.selected_text
        ):
            return
        lines = editor.document.lines
        if not lines or not lines[0].startswith("# ==="):
            return
        for index, line in enumerate(lines[:5]):
            if line.startswith("# 【"):
                editor.move_cursor((index, 0))
                offset = editor.wrapped_document.location_to_offset((index, 0))
                editor.scroll_to(y=offset.y, animate=False, force=True)
                return

    def on_screen_suspend(self) -> None:
        self._stop_timer()

    def on_screen_resume(self) -> None:
        self._schedule_advance()
        for editor in self.query(PythonEditor):
            editor.call_after_refresh(editor.sync_input_cursor)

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

        is_copy = review == "due" or plan == "review"
        if is_copy and self._is_copy and self.exercise_id == exercise_id:
            # 从复习列表切到今日计划（或反向切换）时沿用正在编辑的同一份副本。
            self._review_source = review
            self._review_ids = queue or []
            self._plan_key = plan
            self._update_title()
            self.editor.focus()
            return
        self._cancel_pending()
        if not self.save_edits():
            return
        try:
            if is_copy:
                version = None
                source = review_starter(exercise)
            else:
                version = exercise.path(app.workspace).read_bytes()
                source = version.decode("utf-8-sig")
        except (ValueError, OSError) as error:
            if not self.editor.text:
                self.app.exit(message=str(error))
            else:
                self.notify(str(error), severity="error")
            return
        if remember and not review and not is_copy:
            app.update_progress(lambda state: state.set_current(exercise_id))
        self.exercise_id = exercise_id
        self._review_source = review
        self._review_ids = queue or []
        self._plan_key = plan

        self._show_source(source, version)

    def _show_source(self, source: str, version: bytes | None) -> None:
        # 打开、切题、重置都不应执行学员代码或增加打卡次数。
        self._dirty = False
        self._disk_version = version
        with self.editor.prevent(TextArea.Changed):
            self.editor.load_text(source)
        self._saved_text = self.editor.text
        self.editor.border_title = Text(f"{self.exercise_id}.py")
        self.editor.focus()
        if self.size.width < 72:
            self.call_after_refresh(self._focus_prompt)
        self._update_title()
        self.result_panel.show_instructions(
            marked=has_not_done_marker(source), review=self._is_copy
        )
        self._hint_level = 0
        self.hint_panel.display = False
        self.hint_panel.update("")

    def _update_title(self) -> None:
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        topic = next(t for t in app.manifest.topics if t.id == exercise.topic)
        stats = app.state.stats(app.manifest)
        gap = symbols("  ·  ")
        level = exercise.difficulty + gap if exercise.difficulty else ""
        mode = "独立副本" if self._is_copy else "Python" + gap + "4 空格"
        subtitle = f"{level}{app.state.mastery(exercise.id)}"
        if self._is_copy or self.size.width >= 50:
            subtitle += gap + mode
        if ime.WINDOWS and cell_len(subtitle) + 24 <= self.size.width:
            subtitle += gap + "Ctrl+T 中文输入"
        self.editor.border_subtitle = Text(subtitle)
        width = max(20, (self.size.width or self.app.size.width) - 2)
        title = Text(" >_ 敲码 ", "bold #0b1322 on #53dfc2")
        name = Text(
            "  " + " ".join((exercise.title or exercise.id).split()), "bold #ecf3ff"
        )
        badges = Text()
        if exercise.id in app.state.favorites:
            badges.append(symbols("  ★"), "#ffc474")
        if exercise.id in app.state.mistakes:
            badges.append("  错题", "#ff8e9e")
        show_number = self.has_class("wide") and not (
            self._review_source or self._plan_key
        )
        right = (
            f"第 {app.manifest.exercises_for(topic.id).index(exercise) + 1:02d} 题"
            if show_number
            else ""
        )
        room = (
            width
            - title.cell_len
            - badges.cell_len
            - (cell_len(right) + 2 if right else 0)
        )
        context = "  " + "  /  ".join(p for p in (topic.track, topic.name) if p) + "  /"
        if width >= 64 and cell_len(context) + name.cell_len <= room:
            title.append(context, "#a2b8d2")
            room -= cell_len(context)
        name.truncate(max(1, room), overflow="ellipsis")
        title.append_text(name)
        title.append_text(badges)
        if self._plan_key:
            key = self._plan_key
            count = app.state.daily_counts()[key]
            target = app.state.daily_goals[key]
            self._append_mode(
                title, f"今日计划 · {GOALS[key]} {count}/{target}", "#87bfff"
            )
        elif self._review_source:
            name = REVIEW_SOURCES[self._review_source]
            if self._review_source not in ("targeted", "due"):
                name += "复习"
            index = self._review_ids.index(exercise.id) + 1
            self._append_mode(
                title, f"{name} {index}/{len(self._review_ids)}", "#ffc474"
            )
        elif right:
            title.append(" " * max(2, width - title.cell_len - cell_len(right)))
            title.append(right, "bold #87bfff")
        else:
            done, total = app.state.topic_progress(app.manifest, topic.id)
            progress = Text(f"课题 {done}/{total}", "#53dfc2")
            progress.append(f"  总进度 {stats.completed}/{stats.total}", "#a2b8d2")
            streak = f"  连续 {stats.streak} 天"
            if progress.cell_len + cell_len(streak) <= width:
                progress.append(streak, "#ffc474")
            progress.truncate(width, overflow="ellipsis")
            title.append("\n")
            title.append_text(progress)
        self.query_one("#title-bar", TitleBar).update(title)
        if self.has_class("wide"):
            self.query_one(StudySummary).show_progress(
                app.manifest, app.state, stats, topic.id
            )

    def _append_mode(self, title: Text, mode: str, color: str) -> None:
        width = max(20, (self.size.width or self.app.size.width) - 2)
        suffix = "  F8 续学"
        if cell_len(mode + suffix) > width:
            mode = mode.removeprefix("今日计划 · ")
        label = Text(mode, f"bold {color}")
        label.truncate(width - cell_len(suffix), overflow="ellipsis")
        label.append(suffix)
        title.append("   " if title.cell_len + label.cell_len + 3 <= width else "\n")
        title.append_text(label)

    # ---- 判题 ----

    def _has_edits(self) -> bool:
        # 粘贴和切题、退出可以在同一轮事件中发生，Changed 通知可能还在排队。
        return self._dirty or self.editor.text != self._saved_text

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        if not self._has_edits():
            return  # 这次编辑已保存，或已切换到另一题，不能再触发自动检查。
        self._cancel_pending()
        if not self._dirty:
            self.result_panel.show_result(
                "ready", "编辑中", "停笔 2 秒自动检查  ·  Ctrl+S 立即检查"
            )
        self._dirty = True
        if not self._pause_checks:
            self._debounce_timer = self.set_timer(
                CHECK_DEBOUNCE_SECONDS, self.action_save_and_check
            )

    def action_save_and_check(self) -> None:
        if self._pause_checks:
            return
        self._cancel_pending()
        if not self.save_edits(check=True):
            return
        self.result_panel.show_result("ready", "检查中", "正在运行你的代码…")
        draft = self.editor.text if self._is_copy else None
        self._run_check_worker(self.exercise_id, self._revision, draft)

    def save_edits(self, *, check: bool = False) -> bool:
        """只有保存成功才能离开或判题。无本地改动时先同步外部编辑器的答案。"""
        if self._is_copy:
            self._saved_text = self.editor.text
            self._dirty = False
            return True
        self._dirty = self._has_edits()
        if not (self._dirty or check):
            return True
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        try:
            if not self._dirty:
                version = exercise.path(app.workspace).read_bytes()
                if version != self._disk_version:
                    self._show_source(version.decode("utf-8-sig"), version)
                return True
            data = self._edited_bytes()
            replace_answer(app.workspace, exercise, data, expected=self._disk_version)
            self._disk_version = data
            self._saved_text = self.editor.text
            self._dirty = False
            return True
        except AnswerChanged:
            self._recover_conflict()
        except (OSError, UnicodeError) as error:
            self._save_error(error)
        return False

    def _edited_bytes(self) -> bytes:
        encoding = (
            "utf-8-sig" if (self._disk_version or b"").startswith(BOM_UTF8) else "utf-8"
        )
        return self.editor.text.encode(encoding)

    def _save_error(self, error: Exception) -> None:
        self._cancel_pending()
        self.result_panel.show_result(
            "failed",
            "文件操作未完成 · 编辑内容已保留",
            f"{error}\n请检查文件、编码和写入权限，再按 Ctrl+S 重试。",
        )
        self.notify("文件操作失败，已停留在当前题。", severity="error")

    def _recover_conflict(self) -> None:
        self._cancel_pending()
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        try:
            version = exercise.path(app.workspace).read_bytes()
            source = version.decode("utf-8-sig")
            tip = "已显示最新文件。"
            if self._dirty:
                path = save_draft(app.workspace, exercise, self._edited_bytes())
                tip += f"你的代码已另存到学习目录下的 drafts/{path.name}，可打开对照。"
            self._show_source(source, version)
            self.result_panel.show_result("blocked", "文件已在别处修改 · 未覆盖", tip)
            self.notify(tip, severity="warning", timeout=8)
        except (OSError, UnicodeError) as error:
            self._save_error(error)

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
        if revision != self._revision or self._has_edits():
            return
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        path = exercise.path(app.workspace)
        if not self._is_copy:
            # 外部编辑器可能在判题子进程运行期间再次保存，过期结果不能算到新答案上。
            try:
                if path.read_bytes() != self._disk_version:
                    self._recover_conflict()
                    return
            except OSError as error:
                self._save_error(error)
                return
        badges = []
        was_done = corrected = False
        review_note = ""
        if result.counts_as_attempt:
            try:
                with app.state.edit() as state:
                    # 获取进度锁时可能等过另一窗口的保存，再核对一次磁盘原件。
                    if not self._is_copy and path.read_bytes() != self._disk_version:
                        raise AnswerChanged
                    result.verify_sources(
                        exercise.check_path(app.workspace), self._disk_version
                    )
                    today = date.today()
                    before = state.stats(app.manifest, today=today).achievements
                    was_done = state.is_done(self.exercise_id)
                    corrected = self.exercise_id in state.mistakes
                    # 判题后本轮求助标记会被清空，提前保留本次计分依据。
                    due = state.due_date(self.exercise_id)
                    helped = state.help_used(self.exercise_id)
                    reviews = state.daily_counts(today=today)["review"]
                    state.record_result(
                        self.exercise_id,
                        result.status,
                        today=today,
                        review=self._is_copy,
                        difficulty=exercise.difficulty,
                    )
            except AnswerChanged:
                self._recover_conflict()
                return
            except (OSError, ValueError) as error:
                self.result_panel.show_result("failed", "学习记录未保存", str(error))
                return
            app.state = state
            if self._is_copy and was_done and result.passed:
                if due and due > today:
                    review_note = "尚未到下次复习日，重复检查不改变排期。"
                elif helped:
                    review_note = "本轮看过提示或参考解答，未计入今日独立复习。"
                elif state.daily_counts(today=today)["review"] == reviews:
                    review_note = "今天已记录过这道题，不重复计入复习目标。"
            self._update_title()
            badges = [
                name
                for name in app.state.stats(app.manifest).achievements
                if name not in before
            ]

        if result.passed:
            self._show_success(result, was_done, corrected, badges, review_note)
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
        message = (
            format_cases(result, width=self.size.width - 5) if result.cases else Text()
        )
        if message:
            message.append("\n")
        message.append(problem, "not bold")
        if advice:
            message.append("\n建议  ", "bold #87bfff")
            message.append(advice)
        for badge in badges:
            message.append(f"\n{symbols('★')}  解锁成就 · {badge}", "bold #ffc474")
        self.result_panel.show_result(result.status, heading, message)

    def _show_success(
        self,
        result: CheckResult,
        was_done: bool,
        corrected: bool,
        badges: list[str],
        review_note: str,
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
        message.append(symbols("✓ 全部检查通过"), "bold #53dfc2")
        message.append(
            f"   课题 {done}/{total}   总进度 {stats.completed}/{stats.total}"
        )
        if corrected:
            message.append("   已移出错题本", "#53dfc2")
        if result.cases:
            message.append("\n")
            message.append_text(format_cases(result, width=self.size.width - 5))
        due = app.state.due_date(self.exercise_id)
        mastery = app.state.mastery(self.exercise_id)
        message.append(f"\n{mastery}   ·   {review_status(due)}", "#87bfff")
        if review_note:
            message.append(f"\n{review_note}", "#ffc474")
        elif not self._is_copy and (due is None or due <= date.today()):
            message.append(
                symbols("\n按 F7 → D，选题后按 Enter 从副本重做。"), "#ffc474"
            )
        if badges:
            message.append(
                symbols("\n★ 解锁成就   ") + symbols("  ·  ").join(badges),
                "bold #ffc474",
            )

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
            next_ex = app.state.next_pending_after(exercise, app.manifest)
            if next_ex is not None:
                self._next_id = next_ex.id

        if self._next_id:
            target = app.manifest.exercise(self._next_id)
            message.append(symbols("\n→ 下一题     "), "bold #87bfff")
            message.append(target.title or target.id)
        self.result_panel.show_result("passed", f"{symbols('✓')}  {heading}", message)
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
        level = (self._hint_level + 1) % (len(hints) + 1)
        if level and not self._record_help(min(level, 2)):
            return
        self._hint_level = level
        self.hint_panel.display = level > 0
        if not level:
            return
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

    def _record_help(self, level: int) -> bool:
        return self._app_ref.update_progress(
            lambda state: state.record_help(self.exercise_id, level)
        )

    def action_reference(self) -> None:
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        message = app.refresh_state().lock_message(app.manifest, exercise)
        if message:
            self.notify(message, severity="error")
        elif not has_reference(exercise):
            self.notify("该题没有内置参考解答。")
        elif self._record_help(3):
            from .reference import ReferenceModal

            self.app.push_screen(ReferenceModal(exercise))

    def action_reset(self) -> None:
        self._cancel_pending()
        if self._is_copy:
            exercise = self._app_ref.manifest.exercise(self.exercise_id)
            try:
                self._show_source(review_starter(exercise), None)
            except (OSError, ValueError) as error:
                self._save_error(error)
                return
            self.notify("已重置复习副本，原答案不变。")
            return
        from .reset import ResetModal

        self._pause_checks = True
        self.app.push_screen(ResetModal(self.exercise_id), self._confirm_reset)

    def _confirm_reset(self, confirmed: bool) -> None:
        self._pause_checks = False
        self._dirty = self._has_edits()
        if not confirmed:
            if self._dirty:
                self._debounce_timer = self.set_timer(
                    CHECK_DEBOUNCE_SECONDS, self.action_save_and_check
                )
            return
        app = self._app_ref
        exercise = app.manifest.exercise(self.exercise_id)
        try:
            version = reset_exercise(
                app.workspace,
                exercise,
                expected=self._disk_version,
                edited=self._edited_bytes() if self._dirty else None,
            )
            self._show_source(version.decode("utf-8-sig"), version)
            self.notify("已恢复初始题面，修改过的代码可在 drafts 中找到。")
        except AnswerChanged:
            self._recover_conflict()
        except (OSError, UnicodeError) as error:
            self._save_error(error)

    def action_favorite(self) -> None:
        if not self._app_ref.update_progress(
            lambda state: state.toggle_favorite(self.exercise_id)
        ):
            return
        added = self.exercise_id in self._app_ref.state.favorites
        self._update_title()
        self.notify("已收藏 · F7 查看收藏夹" if added else "已取消收藏")

    def action_keys(self) -> None:
        self.app.push_screen(KeysModal())

    def action_backup(self) -> None:
        from .backup import BackupModal

        if any(w.group == "check" and not w.is_finished for w in self.app.workers):
            self.notify("正在检查代码，请在结果显示后再打开备份。")
            return
        # 打开备份和校验 ZIP 不应触发当前草稿的自动判题。
        self._pause_checks = True
        if self._debounce_timer is not None:
            self._debounce_timer.stop()
            self._debounce_timer = None
        self.app.push_screen(
            BackupModal(
                self._app_ref.workspace, self._save_for_backup, review=self._is_copy
            ),
            self._after_backup,
        )

    def _save_for_backup(self) -> bool:
        changed = self._has_edits()
        if not self.save_edits():
            return False
        if changed:
            self.result_panel.show_result(
                "ready", "练习已保存", "未运行代码  ·  Ctrl+S 或 F12 检查"
            )
        return True

    def _after_backup(self, _: None) -> None:
        self._pause_checks = False
        if self._has_edits():
            self._debounce_timer = self.set_timer(
                CHECK_DEBOUNCE_SECONDS, self.action_save_and_check
            )

    def action_handbook(self) -> None:
        from .handbook import HandbookModal

        topic = self._app_ref.manifest.exercise(self.exercise_id).topic
        self.app.push_screen(HandbookModal(topic))

    def _welcome(self) -> None:
        from .welcome import WelcomeModal

        app = self._app_ref
        target = app.state.resume_exercise(app.manifest)
        step = position(app.manifest, target) if target else "全课已完成 · F7 复习"
        self.app.push_screen(WelcomeModal(step), self._on_welcome)

    def _on_welcome(self, choice: str | None) -> None:
        if not self._app_ref.refresh_state().welcome_seen:
            self._app_ref.update_progress(lambda state: state.finish_welcome())
        if choice == "map":
            self.action_topic_picker()
        elif choice == "start":
            self.action_resume_course()
        else:
            self.action_plan()

    def action_plan(self) -> None:
        from .plan import PlanModal

        self.app.push_screen(PlanModal(self._app_ref), self._on_plan)

    def _on_plan(self, choice: str | None) -> None:
        if choice == "start":
            self._load_plan_item()
        elif choice == "resume":
            self.action_resume_course()
        elif choice == "review":
            app = self._app_ref
            due = app.refresh_state().due_exercises(app.manifest)
            if due:
                self._start_review(("due", due[0].id))
            else:
                self.action_review()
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
        from .learning import StatsModal

        self._app_ref.refresh_state()
        self.app.push_screen(StatsModal(self._app_ref))

    def action_review(self) -> None:
        from .learning import ReviewModal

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
        # 选题需要依次退出题目列表和地图。关闭应用后到达的回调不能再改动续学位置。
        if exercise_id and self._app_ref.accepts_choice(self):
            self.load_exercise(exercise_id)

    def action_exercise_list(self) -> None:
        from .exlist import ExerciseListModal

        if not self._app_ref.accepts_choice(self):
            return
        self._app_ref.refresh_state()
        self.app.push_screen(ExerciseListModal(self._app_ref), self._on_picked)

    def action_topic_picker(self) -> None:
        from .picker import TopicPickerScreen

        if not self._app_ref.accepts_choice(self):
            return
        self._app_ref.refresh_state()
        self.app.push_screen(TopicPickerScreen(self._app_ref), self._on_picked)
