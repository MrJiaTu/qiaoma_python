"""题目文件的写入、冲突保护与重置。"""

from __future__ import annotations

import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

from .locking import workspace_lock
from .manifest import Exercise
from .workspace import create_new_file, packaged_curriculum

_UNSET = object()


def _local_target(workspace: Path, exercise: Exercise) -> Path:
    target = exercise.path(workspace.resolve())
    if target.is_symlink() or target.resolve() != target:
        raise PermissionError("练习路径中含链接，已取消写入。")
    return target


class AnswerChanged(Exception):
    """磁盘已经不是打开时的版本。"""


def replace_answer(
    workspace: Path, exercise: Exercise, data: bytes, *, expected: bytes | None
) -> None:
    """先写完临时文件，再核对磁盘版本并替换。锁仅保护敲码自己的写操作。"""
    target = _local_target(workspace, exercise)
    if expected is None:
        with workspace_lock(workspace):
            try:
                create_new_file(target, data)
            except FileExistsError as error:
                raise AnswerChanged from error
        return
    temp_path = None
    try:
        with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        with workspace_lock(workspace):
            if target.exists():
                mode = target.stat().st_mode
                if not mode & (
                    stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
                ) or not os.access(target, os.W_OK):
                    raise PermissionError("练习文件只读")
                temp_path.chmod(stat.S_IMODE(mode))
            if target.read_bytes() != expected:
                raise AnswerChanged
            temp_path.replace(target)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def save_draft(workspace: Path, exercise: Exercise, text: str | bytes) -> Path:
    """外部冲突或主动重置时，保留一份可直接打开的独立草稿。"""
    folder = workspace.resolve() / "drafts"
    if folder.is_symlink() or folder.resolve() != folder:
        raise PermissionError("草稿目录是链接，已取消写入。")
    folder.mkdir(exist_ok=True)
    with NamedTemporaryFile(
        dir=folder, prefix=f"{exercise.id}-", suffix=".py", delete=False
    ) as temp:
        temp.write(text.encode("utf-8") if isinstance(text, str) else text)
        temp.flush()
        os.fsync(temp.fileno())
    return Path(temp.name)


def reset_exercise(
    workspace: Path,
    exercise: Exercise,
    *,
    expected: bytes | None | object = _UNSET,
    edited: str | bytes | None = None,
) -> bytes:
    """确认重置后先保护已保存和未保存的改动，不修改通关记录。"""
    target = _local_target(workspace, exercise)
    source = exercise.path(packaged_curriculum()).read_bytes()
    target.parent.mkdir(parents=True, exist_ok=True)
    original = target.read_bytes() if target.exists() else None
    if expected is not _UNSET and original != expected:
        raise AnswerChanged
    if original and original != source:
        save_draft(workspace, exercise, original)
    if edited:
        pending = edited.encode("utf-8") if isinstance(edited, str) else edited
        if pending not in (original, source):
            save_draft(workspace, exercise, pending)
    replace_answer(workspace, exercise, source, expected=original)
    return source
