"""离线工作区备份。只读预览后由学员确认恢复到新目录。"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import ClassVar

from rich.text import Text
from textual import events, work
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.geometry import Offset
from textual.screen import ModalScreen
from textual.widgets import Input, Static

from ..core.backup import (
    BackupInfo,
    backup_workspace,
    inspect_backup,
    restore_workspace,
)
from ..core.commands import command
from ..core.workspace import user_path
from ..widgets import ime


class ArchivePath(Input):
    """跟随路径框的可见光标，保留路径内部的全角空格。"""

    @property
    def cursor_screen_offset(self) -> Offset:
        # Textual 在行尾多预留一列以滚动显示光标。输入法需要实际插入点。
        offset = super().cursor_screen_offset
        return offset - (1, 0) if self.cursor_position == len(self.value) else offset

    def on_key(self, event: events.Key) -> None:
        if text := ime.committed_text(self, event):
            selection = getattr(self, "selection", None)
            if selection is None or selection.is_empty:
                self.insert_text_at_cursor(text)
            else:
                self.replace(text, *selection)
        self.call_after_refresh(self._sync_cursor)

    def on_resize(self) -> None:
        self.call_after_refresh(self._sync_cursor)

    def on_input_changed(self) -> None:
        self.call_after_refresh(self._sync_cursor)

    def _sync_cursor(self) -> None:
        if not self.is_attached or not self.has_focus or self.app.focused is not self:
            return
        # 缩窄窗口时光标索引没变，Input 不会重新滚动到插入点。
        region = self.content_region
        if not region.width:
            return
        x = self.cursor_screen_offset.x - region.x
        delta = x - min(max(x, 0), region.width - 1)
        if delta:
            if hasattr(self, "view_position"):  # Textual 0.60
                self.view_position += delta
            else:
                self.scroll_x += delta
        self.app.cursor_position = self.cursor_screen_offset


class BackupModal(ModalScreen[None]):
    DEFAULT_CSS = """
    BackupModal { align: center middle; background: #0b1322 85%; }
    BackupModal > VerticalScroll {
        width: 74; max-width: 96%; height: auto; max-height: 96%;
        background: #111e32; color: #ecf3ff;
        padding: 0 1; border: round #37506c;
        border-title-color: #53dfc2; border-subtitle-color: #a2b8d2;
        scrollbar-size-vertical: 1;
    }
    BackupModal #archive-label { color: #87bfff; margin-top: 1; }
    BackupModal Input { border: round #53dfc2; background: #0b1322; padding: 0 1; }
    BackupModal #archive-actions { color: #87bfff; background: #192b43; text-style: bold; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "close", "返回", priority=True),
        Binding("f3", "switch", "切换", priority=True),
        Binding("f6", "confirm", "恢复", priority=True),
    ]

    def __init__(
        self, workspace: Path, save: Callable[[], bool], *, review: bool
    ) -> None:
        super().__init__()
        self.workspace = workspace.resolve()
        self._save = save
        self._review = review
        self._source: Path | None = None
        self._preview: BackupInfo | None = None
        self._mode = "backup"
        self.busy = False

    def compose(self) -> ComposeResult:
        with VerticalScroll() as panel:
            panel.border_title = "敲码 · 备份和恢复"
            panel.border_subtitle = (
                "Ctrl+T 中文  Esc 返回" if ime.WINDOWS else "Esc 返回"
            )
            yield Static(id="archive-message")
            yield Static(id="archive-label")
            yield ArchivePath(id="archive-path")
            yield Static(id="archive-actions")

    def on_mount(self) -> None:
        self._new_backup()

    def _default(self, title: str) -> str:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        return str(self.workspace.parent / f"敲码-{title}-{stamp}")

    def _show(self, mode: str, message: str, label: str, value: str, keys: str) -> None:
        self._mode = mode
        self.query_one("#archive-message", Static).update(Text(message))
        self.query_one("#archive-label", Static).update(Text(label))
        self.query_one("#archive-actions", Static).update(Text(keys))
        field = self.query_one(Input)
        field.value = value
        field.display = bool(label)
        if field.display:
            field.focus()
            field.cursor_position = len(value)
        else:
            self.query_one(VerticalScroll).focus()
        self.query_one(VerticalScroll).scroll_home(animate=False)

    def _new_backup(self) -> None:
        note = "复习副本不写入备份。" if self._review else "只保存练习，不运行代码。"
        self._show(
            "backup",
            f"{note}\n含题库、答案、草稿和进度。\nZIP 未加密，请妥善保管。",
            "学习目录外的新 ZIP 文件",
            self._default("备份") + ".zip",
            "Enter 备份  F3 选已有 ZIP",
        )

    def action_switch(self) -> None:
        if self.busy:
            return
        if self._mode in {"inspect", "restore", "restored"}:
            self._new_backup()
        else:
            self._show(
                "inspect",
                "请粘贴可信备份的路径。\n先校验并预览，不写文件。",
                "已有的敲码 ZIP 文件",
                str(self._source or ""),
                "Enter 预览  F3 新建备份",
            )

    def action_close(self) -> None:
        if not self.busy:
            self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if self._mode in {"backup", "inspect"}:
            self._start(event.value)

    def action_confirm(self) -> None:
        if self._mode == "restore":
            self._start(self.query_one(Input).value)

    def _start(self, value: str) -> None:
        if self.busy:
            return
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if not value:
            self._error("请先填写完整路径。")
            return
        try:
            path = user_path(value).absolute()
        except (OSError, ValueError, RuntimeError):
            self._error("请检查文件路径或主目录。")
            return
        if self._mode == "backup" and not self._review and not self._save():
            self.dismiss(None)
            return
        self.busy = True
        self.query_one(Input).disabled = True
        self.query_one("#archive-message", Static).update("正在处理，请稍候…")
        self._operate(path)

    def _error(self, message: str) -> None:
        self.query_one("#archive-message", Static).update(Text(message, "#ff8e9e"))

    @work(group="archive")
    async def _operate(self, path: Path) -> None:
        try:
            if self._mode == "backup":
                count = await asyncio.to_thread(backup_workspace, self.workspace, path)
                self._source = path
                self._show(
                    "saved",
                    f"已备份 {count} 个文件\n{path}\n\n请妥善保管这份 ZIP。",
                    "",
                    "",
                    "F3 预览这份备份",
                )
            elif self._mode == "inspect":
                info = await asyncio.to_thread(inspect_backup, path)
                self._source, self._preview = path, info
                progress = (
                    f"通过 {info.completed}/{info.exercises} 题"
                    if info.has_progress
                    else "尚无进度"
                )
                self._show(
                    "restore",
                    f"校验通过 · {info.files} 个文件\n{progress} · {info.drafts} 份草稿\n"
                    "请确认备份来源可信。\n只写新目录，当前目录不变。",
                    "新的学习目录",
                    self._default("恢复"),
                    "F6 确认恢复  F3 新建备份",
                )
            elif self._mode == "restore":
                assert self._source and self._preview
                count = await asyncio.to_thread(
                    restore_workspace, self._source, path, expected=self._preview
                )
                self._show(
                    "restored",
                    f"已恢复 {count} 个文件，当前目录不变。\n"
                    f"退出后在终端打开新目录\n{command('start', workspace=path)}",
                    "",
                    "",
                    "F3 新建备份",
                )
        except (OSError, ValueError, RuntimeError) as error:
            self._error(str(error))
        finally:
            self.busy = False
            field = self.query_one(Input)
            field.disabled = False
            if field.display:
                field.focus()
