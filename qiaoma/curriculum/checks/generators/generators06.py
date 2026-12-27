with _check_cases.case("逐个倒数"):
    assert result == [3, 2, 1], "每次返回当前数字，然后向 1 前进一步。"

with _check_cases.case("迭代到终点"):
    _it = Countdown(2)
    assert iter(_it) is _it, "迭代器的 __iter__ 应返回自身。"
    assert (next(_it, None), next(_it, None)) == (2, 1), "从传入的数字开始倒数。"
    _stop = object()
    assert next(_it, _stop) is _stop and next(_it, _stop) is _stop, "倒数结束后应停止迭代。"

with _check_cases.case("从零开始"):
    _end = object()
    assert next(Countdown(0), _end) is _end, "从 0 开始时不产出数字。"
