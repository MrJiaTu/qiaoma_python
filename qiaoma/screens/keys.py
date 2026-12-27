"""按键栏和完整的键盘说明。按钮文案与可点击区一起按终端列宽排版。"""

from __future__ import annotations

from typing import ClassVar

from rich.cells import cell_len
from rich.style import Style
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.events import Resize
from textual.screen import ModalScreen
from textual.widgets import Static

from ..core.display import symbols
from ..widgets import ime

_NAMES = {
    "escape": "Esc",
    "ctrl+s": "Ctrl+S",
    "ctrl+g": "Ctrl+G",
    "ctrl+r": "Ctrl+R",
    "ctrl+b": "Ctrl+B",
}


def _button(binding: Binding, *, roomy: bool) -> Text:
    key = _NAMES.get(binding.key, binding.key.upper())
    action = binding.action
    click = {"@click": action if "." in action else "screen." + action}
    label = "暂停" if binding.key == "f9" else binding.description
    button = Text(
        f" {key} " if roomy else key,
        Style(
            color="#87bfff", bgcolor="#0b1322" if roomy else None, bold=True, meta=click
        ),
    )
    button.append(" " + label, Style(meta=click))
    return button


def shortcut_bar(bindings: list[BindingType], width: int) -> Text:
    """最多两行，压缩时保留检查、退出和完整键位说明的入口。"""
    actions = {
        b.key: b
        for b in bindings
        if isinstance(b, Binding) and b.key not in {"f12", "ctrl+o"}
    }

    def row(keys, roomy: bool = False) -> Text:
        return Text("  " if roomy else " ").join(
            _button(actions[key], roomy=roomy) for key in keys
        )

    if width >= 130:
        for roomy in (True, False):
            line = row(actions, roomy)
            if line.cell_len <= width:
                return line
    if width >= 71:
        first = [f"f{i}" for i in range(1, 10)]
        second = [key for key in actions if key not in first]
        for roomy in (True, False):
            lines = [row(keys, roomy) for keys in (first, second)]
            if all(line.cell_len <= width for line in lines):
                return Text("\n").join(lines)
    if width < 32:
        return Text("\n").join([row(["f1", "f11"]), row(["ctrl+s", "escape"])])
    rows = [["f1", "f4", "f7", "f11"], ["ctrl+s", "ctrl+g", "escape"]]
    for key in ("f3", "f10", "f5", "ctrl+b", "f2", "f6", "f8", "f9", "ctrl+r"):
        for keys in sorted(rows, key=lambda keys: row(keys).cell_len):
            if row([*keys, key]).cell_len <= width:
                keys.append(key)
                break
    return Text("\n").join(
        row([key for key in actions if key in keys]) for keys in rows
    )


def format_key_guide(width: int) -> Text:
    """按中文列宽选择说明，保留整行按键和动作，避免单独折出一个键名。"""
    rows = [
        ("Ctrl+S / F12", "立刻保存并检查", "保存检查"),
        ("F11 / Ctrl+O", "查看或收起按键说明", "按键说明"),
        ("F1", "依次看两条提示，再按收起", "查看提示"),
        ("Ctrl+R", "查看只读参考解答", "参考解答"),
        ("F10", "查手册，不计求助", "查手册"),
        ("F2", "重置题面，原题需确认", "重置题面"),
        ("F9", "暂停自动跳题，再按进入下一题", "暂停或继续"),
        ("F3", "选题，按 Tab 切换难度", "按难度选题"),
        ("F4", "课程地图，左右键切换轨道", "选课和换轨道"),
        ("F5", "学习统计，按 Tab 查看报告", "统计与报告"),
        ("F6", "收藏或取消收藏当前题", "切换收藏"),
        ("F7", "错题、收藏和专项，按 D 看待复习题", "复习，D 到期"),
        ("F8", "回到课程，继续学习", "继续课程"),
        ("Ctrl+G", "今日计划，方向键调整题量", "今日计划"),
        ("Ctrl+B", "备份学习目录，按 F3 预览和恢复 ZIP", "备份和恢复"),
        ("Esc", "关闭弹窗，做题界面保存并退出", "返回或退出"),
        ("Ctrl+Q", "保存并退出敲码", "保存退出"),
    ]
    if ime.WINDOWS:
        rows.insert(2, ("Ctrl+T", "用系统输入框插入中文", "中文输入框"))
    body = Text()
    for key, long, short in rows:
        if width < 24:
            key = key.replace(" / ", "/")
        column = max(len(key) + 1, 14 if width >= 50 else 8)
        body.append(key.ljust(column), "bold #87bfff")
        body.append((long if column + cell_len(long) <= width else short) + "\n")
    note = (
        "F1 和 Ctrl+R 计入本轮求助。\n到期复习使用独立副本，离开后不保存副本。"
        if width >= 44
        else "F1 和 Ctrl+R 计求助。\n离开会丢弃复习副本。"
    )
    body.append(note, "#ffc474")
    return body


class KeysModal(ModalScreen[None]):
    DEFAULT_CSS = """
    KeysModal { align: center middle; background: #0b1322 85%; }
    KeysModal > VerticalScroll {
        width: 66; max-width: 96%; height: auto; max-height: 94%;
        background: #111e32; color: #ecf3ff;
        padding: 1 2; border: round #37506c;
        border-title-color: #53dfc2; scrollbar-size-vertical: 1;
    }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape,f11,ctrl+o", "close", "返回", priority=True)
    ]

    def compose(self) -> ComposeResult:
        with VerticalScroll() as panel:
            panel.border_title = "敲码 · 快捷键"
            panel.border_subtitle = symbols("↑↓ 滚动   Esc 返回")
            yield Static(format_key_guide(22), id="key-guide")

    def on_resize(self, event: Resize) -> None:
        # 左右内边距、边框和滚动条各占用终端列。
        width = min(66, event.size.width * 96 // 100) - 7
        self.query_one("#key-guide", Static).update(format_key_guide(width))

    def action_close(self) -> None:
        self.dismiss(None)
