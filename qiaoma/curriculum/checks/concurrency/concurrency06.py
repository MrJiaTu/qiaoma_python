import threading as _threading
from unittest.mock import patch as _patch

assert departed == ["出发"], "乘客应在发车后记录一次出发。"
_signals = [obj for obj in globals().values() if isinstance(obj, _threading.Event)]
assert len(_signals) == 1 and _signals[0].is_set(), "主线程要设置发车信号。"
_event = _signals[0]

# 让乘客先到，只有真正调用 Event.wait 才模拟发车。
departed.clear()
_event.clear()


def _grant_signal(timeout=None):
    assert not departed, "信号发出前不能先记录出发。"
    assert timeout is None or timeout > 0, "超时为 0 时不会等待信号。"
    assert not _event.is_set(), "乘客线程不能给自己发送发车信号。"
    _event.set()
    return True


with _patch.object(_event, "wait", side_effect=_grant_signal) as _wait:
    wait_train()

assert _wait.called and departed == ["出发"], "请在乘客线程里先等待信号，再记录出发。"
