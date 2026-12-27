"""原文件重置必须由学习者主动确认，按回车默认取消。"""

from typing import ClassVar

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import BindingType
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Static


class ResetModal(ModalScreen[bool]):
    DEFAULT_CSS = """
    ResetModal { align: center middle; background: #0b1322 85%; }
    ResetModal > VerticalScroll {
        width: 62;
        max-width: 96%;
        height: auto;
        max-height: 96%;
        border: round #ffc474;
        background: #111e32;
        color: #ecf3ff;
        padding: 1 2;
    }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        ("escape,enter,n,N", "cancel", "取消"),
        ("y,Y", "confirm", "确认重置"),
    ]

    def __init__(self, exercise_id: str) -> None:
        super().__init__()
        self.exercise_id = exercise_id

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            message = Text("恢复初始题面？", "bold #ffc474")
            message.append(f"  {self.exercise_id}.py\n\n", "#a2b8d2")
            message.append(
                "将替换当前代码，通关记录保留。\n修改过的代码会先保存到 drafts 文件夹。\n\n",
                "#ecf3ff",
            )
            message.append(" Enter / Esc 取消 ", "bold #0b1322 on #53dfc2")
            message.append("   Y 确认重置", "bold #ffb28e")
            yield Static(message)

    def action_cancel(self) -> None:
        self.dismiss(False)

    def action_confirm(self) -> None:
        self.dismiss(True)
