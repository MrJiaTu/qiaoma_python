"""同一工作区的多个敲码进程只在读写本地文件时短暂互斥。"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:
    import fcntl


@contextmanager
def workspace_lock(workspace: Path) -> Iterator[None]:
    """锁随文件描述符关闭而释放。保留锁文件，避免等待者锁定旧文件。"""
    # Windows 字节范围锁允许锁定文件末尾之后的字节。所有进程从偏移 0 开始。
    with (workspace / ".qiaoma.lock").open("a+b") as handle:
        handle.seek(0)
        if os.name == "nt":
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield
