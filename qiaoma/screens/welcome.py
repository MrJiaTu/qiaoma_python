"""首次学习引导。试写只检查一个算式的语法树，不运行代码或写入进度。"""

from __future__ import annotations

import ast
from typing import ClassVar

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.events import Resize
from textual.screen import ModalScreen
from textual.widgets import Static, TextArea
from textual.widgets.text_area import Selection

from ..core.display import symbols
from ..widgets.editor import PythonEditor

_TRIAL = "total = 3 + 4"
_TEAL = "#53dfc2"
_MUTED = "#a2b8d2"
_BLUE = "#87bfff"
_GOLD = "#ffc474"


def _trial_error(source: str) -> str | None:
    """仅接受给 total 赋值的单行乘法，允许前后换序、加空格、括号及注释。"""
    line = source.strip()
    if not line or "\n" in line or len(line) > 160:
        return "只需填写一行。按 F2 恢复原来的算式。"
    try:
        statements = ast.parse(line).body
    except (SyntaxError, ValueError):
        return "检查符号和括号。请用英文输入法键入 *。"
    match statements:
        case [ast.Assign(targets=[ast.Name(id="total")], value=value)]:
            pass
        case _:
            return "保留左侧的 total =，在右侧写算式。"
    match value:
        case ast.BinOp(left=ast.Constant(value=a), right=ast.Constant(value=b)) if (
            type(a) is int and type(b) is int and {a, b} == {3, 4}
        ):
            if isinstance(value.op, ast.Mult):
                return None
            if isinstance(value.op, ast.Add):
                return "3 + 4 得到 7。每盒都有 4 支，要算 3 个 4。"
            return "试试乘法。Python 中的乘号是 *。"
        case ast.Constant(value=12):
            return "总数正确！这次请写出 3 和 4 相乘的算式。"
        case _:
            return "请用题目中的盒数 3 和每盒支数 4 相乘。"


class WelcomeModal(ModalScreen[str]):
    """认识做题流程、修改一次代码，再选择从哪里开始学习。"""

    DEFAULT_CSS = """
    WelcomeModal { align: center middle; background: #0b1322 90%; }
    WelcomeModal > VerticalScroll {
        width: 76;
        max-width: 96%;
        height: auto;
        max-height: 96%;
        border: round #37506c;
        border-title-color: #53dfc2;
        border-title-style: bold;
        background: #111e32;
        color: #ecf3ff;
        padding: 1 3;
        scrollbar-size-vertical: 1;
    }
    WelcomeModal #welcome-steps { margin-bottom: 1; }
    WelcomeModal #welcome-body { margin-bottom: 1; }
    WelcomeModal #welcome-code, WelcomeModal #welcome-code:focus {
        height: 3;
        border: round #53dfc2;
        border-title-color: #87bfff;
        border-subtitle-color: #a2b8d2;
        background: #192b43;
        margin-bottom: 1;
    }
    WelcomeModal #welcome-keys {
        padding: 0 1;
        background: #192b43;
        margin-top: 1;
    }
    WelcomeModal.compact > VerticalScroll { padding: 0 1; }
    WelcomeModal.compact #welcome-code { margin-bottom: 0; }
    WelcomeModal.compact #welcome-keys { padding: 0; }
    WelcomeModal.narrow > VerticalScroll { max-width: 100%; }
    WelcomeModal.narrow #welcome-steps, WelcomeModal.narrow #welcome-body { margin-bottom: 0; }
    WelcomeModal.narrow #welcome-keys { margin-top: 0; }
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "advance", "继续", priority=True),
        Binding("ctrl+s,f12", "check_trial", "检查", priority=True),
        Binding("f1", "hint", "提示", priority=True),
        Binding("f2", "reset_trial", "重来", priority=True),
        Binding("f4", "map", "选课", priority=True),
        Binding("ctrl+g", "plan", "计划", priority=True),
        Binding("escape", "skip", "跳过", priority=True),
    ]

    def __init__(self, next_step: str = "") -> None:
        super().__init__()
        self._next_step = next_step
        self._step = 0

    def compose(self) -> ComposeResult:
        with VerticalScroll() as frame:
            frame.border_title = ">_ 敲码   ·   新手引导"
            yield Static(id="welcome-steps")
            yield Static(id="welcome-body")
            editor = PythonEditor(_TRIAL, show_line_numbers=True, id="welcome-code")
            editor.border_title = "试写区"
            editor.border_subtitle = "不保存"
            editor.display = False
            yield editor
            yield Static(id="welcome-note")
            yield Static(id="welcome-keys")

    def on_mount(self) -> None:
        self._show_step()

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width < 80 or event.size.height < 22, "compact")
        self.set_class(event.size.width < 40, "narrow")
        self._render_page()

    def _show_step(self) -> None:
        editor = self.query_one(PythonEditor)
        editor.display = self._step == 1
        if self._step == 1:
            self.action_reset_trial()
        else:
            self.query_one(VerticalScroll).focus()
        self._render_page()
        self.query_one(VerticalScroll).scroll_home(animate=False)

    def _render_page(self) -> None:
        compact = self.has_class("compact")
        narrow = self.has_class("narrow")
        steps = Text()
        labels = (
            ("认识", "试写", "开始")
            if compact
            else ("认识敲码", "试写一行", "开始学习")
        )
        for i, name in enumerate(labels):
            if i:
                steps.append(
                    symbols(" ── ") if compact else symbols("   ━━━━━━━━━━   "),
                    _TEAL if i <= self._step else "#37506c",
                )
            label = (symbols("✓") if i < self._step else str(i + 1)) + " " + name
            steps.append(
                f" {label} " if not compact else label,
                "bold #0b1322 on #53dfc2" if i == self._step else _MUTED,
            )
        self.query_one("#welcome-steps", Static).update(steps)
        body = Text()
        keys = Text()
        gap = "\n" if compact else "\n\n"
        if self._step == 0:
            body.append("欢迎来到敲码", "bold")
            body.append("\n从改一行代码学 Python。" + gap, _MUTED)
            body.append("读题  ", f"bold {_BLUE}")
            body.append("先看开头的任务说明。\n")
            body.append("动手  ", f"bold {_BLUE}")
            body.append("改好代码，再删整行\n      " if narrow else "改好后删除整行 ")
            body.append("# 我还没做完\n", _GOLD)
            body.append("检查  ", f"bold {_BLUE}")
            if narrow:
                body.append("按 Ctrl+S 或 F12\n      停笔 2 秒也会检查。")
            else:
                body.append("正式练习按 Ctrl+S 或 F12，停笔 2 秒也会自动检查。")
            self._note(
                "热身按 Enter 检查，不记进度"
                if narrow
                else "热身按 Enter 检查，不记进度。",
                _TEAL,
            )
            keys.append(" Enter 开始试写 ", "bold #0b1322 on #53dfc2")
        elif self._step == 1:
            body.append("一共有多少支彩笔？", "bold")
            body.append(
                "\n每盒 4 支，算 3 盒。用乘法。"
                if narrow
                else "\n每盒 4 支。用乘法算出 3 盒的总数。"
            )
            keys.append(" Enter 检查 ", "bold #0b1322 on #53dfc2")
            keys.append(" F1 提示 F2 重来" if narrow else "  F1 提示  F2 重来")
        else:
            body.append(symbols("✓  热身通过"), f"bold {_TEAL}")
            body.append(symbols("    3 × 4 = 12 支") + gap, f"bold {_GOLD}")
            if self._next_step:
                step = Text(self._next_step, f"bold {_BLUE}")
                step.truncate(max(22, self.size.width - 9), overflow="ellipsis")
                body.append_text(step)
                body.append(gap)
            else:
                body.append("接下来试试正式练习。" + gap)
            body.append("F10    ", f"bold {_BLUE}")
            body.append("查手册，不计求助。\n")
            body.append("F1     ", f"bold {_BLUE}")
            body.append("看提示，计入求助。\n")
            body.append("Ctrl+R ", f"bold {_BLUE}")
            body.append(
                "看解答，计入求助。\n" if narrow else "看参考解答，计入求助。\n"
            )
            body.append("F4     ", f"bold {_BLUE}")
            body.append("在地图上自由选课。")
            if not compact:
                body.append(symbols("\nF7 → D "), f"bold {_BLUE}")
                body.append("首次通过后，第二天从副本复习。")
                body.append("\nF11 或 Ctrl+O  ", f"bold {_BLUE}")
                body.append("查看全部按键。")
            self._note("代码和进度保存在本机。", _TEAL)
            keys.append(" Enter 开始练习 ", "bold #0b1322 on #53dfc2")
            keys.append(" Ctrl+G 计划" if narrow else "  Ctrl+G 今日计划")
        keys.append("\nEsc 跳过" if compact and self._step else "   Esc 跳过", _MUTED)
        self.query_one("#welcome-body", Static).update(body)
        self.query_one("#welcome-keys", Static).update(keys)

    def _note(self, message: str, color: str) -> None:
        self.query_one("#welcome-note", Static).update(Text(message, color))

    def _select_sign(self) -> None:
        sign = _TRIAL.index("+")
        self.query_one(PythonEditor).selection = Selection((0, sign), (0, sign + 1))

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        if self._step == 1:
            self._note("按 Ctrl+S 或 Enter 检查这个算式。", _BLUE)

    def action_advance(self) -> None:
        if self._step == 0:
            self._step = 1
            self._show_step()
        elif self._step == 1:
            self.action_check_trial()
        else:
            self.dismiss("start")

    def action_check_trial(self) -> None:
        if self._step != 1:
            return
        error = _trial_error(self.query_one(PythonEditor).text)
        if error:
            self._note(error, _GOLD)
            return
        self._step = 2
        self._show_step()

    def action_hint(self) -> None:
        if self._step == 1:
            self._note("3 盒各 4 支是 4 + 4 + 4。用 * 表示乘法。", _BLUE)

    def action_reset_trial(self) -> None:
        if self._step == 1:
            editor = self.query_one(PythonEditor)
            with editor.prevent(TextArea.Changed):
                editor.load_text(_TRIAL)
            editor.focus()
            self._select_sign()
            self._note("已选中 +，直接输入乘号 *。", _BLUE)

    def action_skip(self) -> None:
        self.dismiss("skip")

    def action_plan(self) -> None:
        self.dismiss("plan")

    def action_map(self) -> None:
        self.dismiss("map")
