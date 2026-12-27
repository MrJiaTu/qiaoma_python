"""敲码 TUI 应用入口。"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import ClassVar

from rich.segment import Segments
from rich.text import Text
from textual.app import App
from textual.binding import Binding, BindingType
from textual.screen import Screen
from textual.scrollbar import ScrollBar, ScrollBarRender
from textual.widget import Widget

from .core.commands import command
from .core.display import PLAIN
from .core.manifest import load_manifest
from .core.state import State
from .screens.exercise import ExerciseScreen


class _SimpleBar(ScrollBarRender):
    """保留滑块的颜色和鼠标区域，只更换两端的分数方块。"""

    @classmethod
    def render_bar(cls, *args, **kwargs) -> Segments:
        bar = super().render_bar(*args, **kwargs)
        for i, part in enumerate(bar.segments):
            if not part.text.isascii():
                bar.segments[i] = part._replace(text="#" * len(part.text))
        return bar


class QiaomaApp(App):
    """终端手敲 Python 学习应用。"""

    TITLE = "敲码 qiaoma"
    SUB_TITLE = "在终端里手敲 Python"
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+q", "quit", "退出", priority=True, show=False)
    ]

    CSS = """
    Screen {
        layout: vertical;
    }
    ExerciseScreen {
        background: #0b1322;
        color: #ecf3ff;
    }
    #title-bar {
        height: auto;
        padding: 0 1;
        background: #192b43;
    }
    #work-area { height: 1fr; }
    ExerciseScreen.wide StudySummary { display: block; }
    #editor, #editor:focus {
        width: 1fr;
        height: 1fr;
        border: round #37506c;
        border-title-color: #87bfff;
        border-subtitle-color: #a2b8d2;
        background: #111e32;
        scrollbar-size-vertical: 1;
        scrollbar-color: #37506c;
        scrollbar-background: #111e32;
    }
    #editor:focus { border-title-color: #53dfc2; }
    #panels {
        height: auto;
        max-height: 45%;
        scrollbar-size-vertical: 1;
    }
    """

    # 兼容样式只叠加在当前应用。各组件仍能直接在普通 Textual App 中使用。
    _PLAIN_CSS = """
    #editor, #editor:focus, StudySummary, CoursePanel, ResultPanel,
    ModalScreen > VerticalScroll, ReviewModal > Vertical, ReferenceModal > Vertical,
    ReviewModal OptionList, ReviewModal OptionList:focus { border: ascii #37506c; }
    #welcome-code, #welcome-code:focus, BackupModal Input, ResultPanel.passed {
        border: ascii #53dfc2;
    }
    ResultPanel.failed { border: ascii #ff8e9e; }
    ResultPanel.blocked, ResetModal > VerticalScroll { border: ascii #ffc474; }
    HintPanel { border: ascii #87bfff; }
    CoursePanel ListView:focus > ListItem.-highlight { border-left: ascii #53dfc2; }
    """

    def __init__(
        self,
        workspace: Path,
        start_with_picker: bool = False,
        review_source: str | None = None,
        *,
        show_plan: bool = False,
        show_welcome: bool | None = False,
        start_plan: bool = False,
    ) -> None:
        super().__init__()
        if PLAIN.get():
            self.CSS += self._PLAIN_CSS
        self.workspace = Path(workspace)
        self.manifest = load_manifest(self.workspace)
        self.state = State.load(self.workspace)
        self._start_with_picker = start_with_picker
        self._review_source = review_source
        self._show_plan = show_plan
        self._show_welcome = (
            not self.state.welcome_seen
            and not self.state.completed
            and not self.state.current_id
            if show_welcome is None
            else show_welcome
        )
        self._start_plan = start_plan

    def _start_widget(self, parent: Widget, widget: Widget) -> None:
        # Textual 0.60 与 8.x 都在这里动态挂接滚动条，它不在 compose 树中。
        # 只给当前实例指定渲染器，避免修改其他应用共用的 ScrollBar 类。
        if PLAIN.get() and isinstance(widget, ScrollBar):
            widget.renderer = _SimpleBar
        super()._start_widget(parent, widget)

    def accepts_choice(self, screen: Screen) -> bool:
        """只允许栈顶界面处理选题消息，忽略切换界面前排队的重复按键。"""
        return self.is_running and bool(self.screen_stack) and self.screen is screen

    def refresh_state(self) -> State:
        try:
            self.state = self.state.refreshed()
        except (OSError, ValueError) as error:
            # 已打开的界面保留上次读到的进度，写入时仍会在锁内重新校验。
            self.notify(f"学习记录未刷新 · {error}", severity="error")
        return self.state

    def update_progress(self, change: Callable[[State], object]) -> bool:
        """保存快捷键操作。失败时保留当前画面和编辑内容，不假报保存成功。"""
        try:
            with self.state.edit() as latest:
                change(latest)
        except (OSError, ValueError) as error:
            self.notify(f"学习记录未保存 · {error}", severity="error")
            return False
        return True

    def on_mount(self) -> None:
        if self._review_source:
            queue = self.state.review_exercises(self.manifest, self._review_source)
            if not queue:
                self.exit(message="本次没有可复习的题目。")
                return
            start = queue[0]
        else:
            start = self.state.resume_exercise(self.manifest)
            # 已毕业的学员打开今日计划时，避免在弹窗背后展示待复习题的原答案。
            if start is None and self._show_plan:
                due = self.state.due_exercises(self.manifest)
                if due:
                    start = due[0]
                    self._review_source = "due"
            if (
                start is None
                and (self._start_with_picker or self._show_plan or self._start_plan)
                and self.manifest.exercises
            ):
                start = self.manifest.exercises[0]
            if start is None:
                topics = command("topics", workspace=self.workspace)
                review = command("review", "due", "--start", workspace=self.workspace)
                self.exit(
                    message=Text(
                        f"恭喜毕业！\n回顾课程 · {topics}\n到期复习 · {review}"
                    )
                )
                return
        screen = ExerciseScreen(
            self,
            start.id,
            open_picker=self._start_with_picker,
            review_source=self._review_source,
            show_plan=self._show_plan,
            show_welcome=self._show_welcome,
            start_plan=self._start_plan,
        )
        self.push_screen(screen)

    async def action_quit(self) -> None:
        if any(w.group == "archive" and not w.is_finished for w in self.workers):
            self.notify("正在处理备份，请完成后再退出。")
            return
        for screen in self.screen_stack:
            if isinstance(screen, ExerciseScreen) and not screen.save_edits():
                return
        self.exit()
