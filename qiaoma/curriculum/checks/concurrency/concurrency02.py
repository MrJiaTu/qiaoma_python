import threading as _threading
from runpy import run_path as _run_path
from unittest.mock import patch as _patch

_expected = ["页0", "页1", "页2"]
assert count == 3 and sorted(pages) == _expected, "等三个线程爬取不同页面后再汇总。"

# 模拟慢线程：直到主线程 join 才完成各自的任务，不依赖实际调度或 sleep。
_pending = set()
_finished = set()


def _join(thread, timeout=None):
    assert _threading.current_thread() is _threading.main_thread(), "请在主线程中等待。"
    if thread in _pending:
        _pending.remove(thread)
        thread.run()
        _finished.add(thread)


with (
    _patch.object(_threading.Thread, "start", lambda thread: _pending.add(thread)),
    _patch.object(_threading.Thread, "join", _join),
):
    _trial = _run_path("exercises/concurrency/concurrency02.py", run_name=__name__)

assert not _pending and len(_finished) == 3, "要逐个 join 等待三个线程结束。"
assert _trial.get("count") == 3 and sorted(_trial["pages"]) == _expected, (
    "主线程要等最后一个线程也结束，才能统计页数。"
)
