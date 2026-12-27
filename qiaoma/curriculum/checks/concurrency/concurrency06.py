import threading as _threading
from unittest.mock import patch as _patch

with _check_cases.case("一次发车"):
    assert departed == ["出发"], "乘客应在发车后记录一次出发。"

_signals = [obj for obj in globals().values() if isinstance(obj, _threading.Event)]
with _check_cases.case("主线程发信号"):
    assert len(_signals) == 1 and _signals[0].is_set(), "主线程要设置发车信号。"


def _grant_signal(timeout=None):
    assert not departed, "信号发出前不能先记录出发。"
    assert timeout is None or timeout > 0, "超时为 0 时不会等待信号。"
    assert not _event.is_set(), "乘客线程不能给自己发送发车信号。"
    if timeout is not None and _wait.call_count == 1:
        return False
    _event.set()
    return True


with _check_cases.case("乘客先到"):
    assert len(_signals) == 1, "用共享的 Event 传递信号。"
    _event = _signals[0]
    departed.clear()
    _event.clear()
    with _patch.object(_event, "wait", side_effect=_grant_signal) as _wait:
        wait_train()
    assert _wait.called and _event.is_set() and departed == ["出发"], (
        "等到信号发出再记录一次出发。限时等待返回 False 时还没有信号。"
    )
