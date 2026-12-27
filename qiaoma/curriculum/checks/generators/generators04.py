import itertools as _itertools

with _check_cases.case("前五项"):
    assert list(_itertools.islice(fib(), 5)) == [1, 1, 2, 3, 5], (
        "从 1 和 1 开始，每次同时更新相邻两项。"
    )

with _check_cases.case("按需继续取值"):
    _sequence = fib()
    assert iter(_sequence) is _sequence, "请按需产生每项，不能返回预先计算好的列表。"
    _a, _b = 1, 1
    for _index in range(1, 65):
        assert next(_sequence, None) == _a, f"第 {_index} 项不符，请持续递推。"
        _a, _b = _b, _a + _b

with _check_cases.case("两个生成器互不影响"):
    _left, _right = fib(), fib()
    list(_itertools.islice(_left, 7))
    assert next(_right, None) == 1 and next(_left, None) == 21, (
        "每次调用 fib() 都应从头建立一份独立的序列。"
    )
