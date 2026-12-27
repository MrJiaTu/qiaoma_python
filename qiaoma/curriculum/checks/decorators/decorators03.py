with _check_cases.case("位置参数"):
    assert result == 20, "将价格传给原函数，返回数值的两倍。"

with _check_cases.case("关键字参数"):
    _add = double(lambda a, b: a + b)
    assert _add(3, b=4) == 14 and price(n=0) == 0, "位置和关键字参数都要传过去。"

with _check_cases.case("只调用一次"):
    _calls = []
    _wrapped = double(lambda n: _calls.append(n) or n)
    assert _wrapped(6) == 12 and _calls == [6], "把一次调用的结果翻倍，避免把原操作执行两次。"
