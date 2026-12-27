"""同一工作区的多个敲码进程只在读写本地文件时短暂互斥。"""

from __future__ import annotations

import errno
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from time import monotonic, sleep

if os.name == "nt":
    import msvcrt
else:
    import fcntl


def _acquire(fd: int) -> None:
    """等候备份、升级等慢操作。设备错误直接上报，超时也不能绕过锁。"""
    # Windows 的 LK_LOCK 每隔 1 秒才重试，连续 10 次冲突就会报死锁。
    # 两个平台都主动控制间隔，避免等待很久才发现锁早已释放。
    deadline = monotonic() + 30
    while True:
        try:
            if os.name == "nt":
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except OSError as error:
            if error.errno not in (errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK):
                raise
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise TimeoutError(
                    "学习目录仍被占用，等待超时。请等其他窗口的操作完成后重试。"
                ) from error
            sleep(min(0.05, remaining))


@contextmanager
def workspace_lock(workspace: Path) -> Iterator[None]:
    """锁随文件描述符关闭而释放。保留锁文件，避免等待者锁定旧文件。"""
    lock = workspace / ".qiaoma.lock"
    if lock.is_symlink():
        raise PermissionError("学习目录的锁文件是链接，已取消写入。")
    # Windows 字节范围锁允许锁定文件末尾之后的字节。所有进程从偏移 0 开始。
    with lock.open("a+b") as handle:
        handle.seek(0)
        _acquire(handle.fileno())
        yield
