import threading as _threading
from runpy import run_path as _run_path
from unittest.mock import patch as _patch

assert done == ["完成"], f"线程应执行一次任务：{done}"

# 再跑一遍，这次跳过工作线程的任务，确认“完成”确实来自该线程。
_started = []
_start = _threading.Thread.start


def _skip_work(thread):
    _started.append(thread)
    thread.run = lambda: None
    _start(thread)


with _patch.object(_threading.Thread, "start", _skip_work):
    _trial = _run_path("exercises/concurrency/concurrency01.py", run_name=__name__)

assert len(_started) == 1 and _trial.get("done") == [], (
    "请用 start 启动一个线程，让下载任务在线程中记录完成。"
)
