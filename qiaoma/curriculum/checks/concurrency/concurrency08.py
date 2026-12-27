import threading as _threading
from unittest.mock import patch as _patch

_conditions = [obj for obj in globals().values() if isinstance(obj, _threading.Condition)]

with _check_cases.case("厨房通知"):
    assert picked == ["取餐"], "顾客应在餐做好后取餐一次。"
    assert len(_conditions) == 1, "请用一个 Condition 协调顾客和厨房。"
    _condition = _conditions[0]
    ready = False
    with _patch.object(_condition, "notify", wraps=_condition.notify) as _notice:
        kitchen()
        assert ready and _notice.called, "厨房备餐后要通知等待的顾客。"


def _wake(timeout=None):
    global ready
    assert not picked and not ready, "没备好时才需要等待，备好后才能取餐。"
    _condition.notify(0)  # 和 wait 一样，须持有条件锁。
    ready = _wait.call_count == 3
    return True


with _check_cases.case("反复唤醒"):
    picked.clear()
    ready = False
    with _patch.object(_condition, "wait", side_effect=_wake) as _wait:
        customer()
    assert _wait.call_count == 3 and picked == ["取餐"], (
        "每次唤醒后都应重新检查 ready，可用 wait_for 或 while 配合 wait。"
    )

with _check_cases.case("餐已备好"):
    picked.clear()
    ready = True
    with _patch.object(_condition, "wait", side_effect=_wake):
        customer()
    assert picked == ["取餐"], "厨房先备好时直接取餐，无需再等。"
