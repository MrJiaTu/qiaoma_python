from contextlib import ExitStack as _Stack
from unittest.mock import patch as _patch

with _check_cases.case("两把锁"):
    assert locks == {"A": True, "B": True}, "退出时两把锁都要锁上。"

with _check_cases.case("增加一把锁"):
    _locks = {"甲": False, "乙": False, "丙": False}
    assert _check_cases.replay({"locks": _locks})["locks"] == {"甲": True, "乙": True, "丙": True}, (
        "请为每一把锁分别登记收尾动作。"
    )

with _check_cases.case("退出时才落锁"):
    _exit = _Stack.__exit__
    _changes = []
    _sample = {"丁": False}

    def _watch(stack, *args):
        before = _sample.copy()
        result = _exit(stack, *args)
        _changes.append((before, _sample.copy()))
        return result

    with _patch.object(_Stack, "__exit__", _watch):
        _check_cases.replay({"locks": _sample})
    assert ({"丁": False}, {"丁": True}) in _changes, (
        "先登记回调，让 ExitStack 在退出时调用。不要提前执行落锁函数。"
    )
