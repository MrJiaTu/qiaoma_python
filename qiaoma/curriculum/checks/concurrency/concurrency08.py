import threading as _threading
from unittest.mock import patch as _patch

assert picked == ["取餐"], "顾客应在餐做好后取餐一次。"
_conditions = [
    obj for obj in globals().values() if isinstance(obj, _threading.Condition)
]
assert len(_conditions) == 1, "请用一个 Condition 协调顾客和厨房。"
_condition = _conditions[0]

picked.clear()
ready = False
with _patch.object(_condition, "notify", wraps=_condition.notify) as _notice:
    kitchen()
    assert ready and _notice.called, "厨房备餐后要通知等待的顾客。"


# 第一次被唤醒时餐还没好，第二次才备好。餐已备好时则不应再等待。
def _wake(timeout=None):
    global ready
    assert not picked and not ready, "餐没好时才能等待，备好后才能记录取餐。"
    _condition.notify(0)  # 和 wait 一样，须持有条件锁
    ready = _wait.call_count == 2
    return True


ready = False
with _patch.object(_condition, "wait", side_effect=_wake) as _wait:
    customer()
    assert _wait.call_count == 2 and picked == ["取餐"], (
        "唤醒后要再次检查 ready，可用 wait_for 或 while 配合 wait。"
    )
    picked.clear()
    ready = True
    customer()
    assert picked == ["取餐"], "若厨房先备好了餐，顾客可以直接取餐。"
