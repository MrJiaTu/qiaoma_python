with _check_cases.case("问候计数"):
    assert say_hi.count == 3, "say_hi 已调用三次，应分别计数。"

with _check_cases.case("独立实例和参数"):
    _other = CountCalls(lambda x, y: x + y)
    assert _other(2, y=7) == 9 and _other.count == 1, "每个实例独立计数，同时透传参数和返回值。"
    assert say_hi() == "你好" and say_hi.count == 4, "另一实例不应改变原计数。"

with _check_cases.case("调用与计数一一对应"):
    _received = []
    _record = CountCalls(lambda x: _received.append(x))
    _record("甲")
    _record("乙")
    assert _received == ["甲", "乙"] and _record.count == 2, "每次调用只执行一次原函数并增加一次计数。"
