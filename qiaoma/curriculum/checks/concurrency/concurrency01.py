from threading import Thread as _Thread
from unittest.mock import patch as _patch

with _check_cases.case("一次下载"):
    assert done == ["完成"], "下载完成后记录一次。"

with _check_cases.case("工作线程负责下载"):
    _started = []
    _original_start = _Thread.start

    def _skip_work(thread):
        _started.append(thread)
        thread.run = lambda: None
        _original_start(thread)

    with _patch.object(_Thread, "start", _skip_work):
        _trial = _check_cases.replay()
    assert len(_started) == 1 and _trial.get("done") == [], (
        "把下载函数交给线程，用 start 启动，不要在主线程直接执行下载。"
    )

with _check_cases.case("主线程等到下载完成"):
    assert _check_cases.replay_threads(1)["done"] == ["完成"], "请等下载结束再退出。"
