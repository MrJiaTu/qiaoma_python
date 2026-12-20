"""题目文件的写入、冲突保护与重置。"""

from __future__ import annotations

import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

from .locking import workspace_lock
from .manifest import Exercise
from .workspace import packaged_curriculum


class AnswerChanged(Exception):
    """磁盘已经不是打开时的版本。"""


def replace_answer(
    workspace: Path, exercise: Exercise, data: bytes, *, expected: bytes | None
) -> None:
    """先写完临时文件，再核对磁盘版本并替换。锁仅保护敲码自己的写操作。"""
    target = exercise.path(workspace)
    temp_path = None
    try:
        with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            temp.write(data)
        with workspace_lock(workspace):
            if target.exists():
                mode = target.stat().st_mode
                if not mode & (
                    stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
                ) or not os.access(target, os.W_OK):
                    raise PermissionError("练习文件只读")
                temp_path.chmod(stat.S_IMODE(mode))
            if expected is not None and target.read_bytes() != expected:
                raise AnswerChanged
            temp_path.replace(target)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def save_draft(workspace: Path, exercise: Exercise, text: str) -> Path:
    """仅在外部修改和本地编辑冲突时，另外保留当前草稿。"""
    folder = workspace / "drafts"
    folder.mkdir(exist_ok=True)
    with NamedTemporaryFile(
        dir=folder, prefix=f"{exercise.id}-", suffix=".py", delete=False
    ) as temp:
        temp.write(text.encode("utf-8"))
    return Path(temp.name)


def reset_exercise(
    workspace: Path, exercise: Exercise, *, expected: bytes | None = None
) -> bytes:
    """用内置初始题面恢复普通练习，不修改通关记录。"""
    source = exercise.path(packaged_curriculum()).read_bytes()
    exercise.path(workspace).parent.mkdir(parents=True, exist_ok=True)
    replace_answer(workspace, exercise, source, expected=expected)
    return source
