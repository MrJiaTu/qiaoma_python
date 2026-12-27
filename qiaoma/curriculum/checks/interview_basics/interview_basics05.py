with _check_cases.case("预测结果"):
    assert answer == "不会报错", "元组里的可变对象仍然可以修改。"

with _check_cases.case("元组中的列表"):
    assert isinstance(t, tuple) and t == (1, [2, 3, 4]) and modified is False, (
        "请保留元组和追加操作，检查 TypeError 有没有发生。"
    )

with _check_cases.case("仍是原来的列表"):
    _items = [7]
    _original = (1, _items)
    _trial = _check_cases.replay({"t": _original})
    assert _trial["t"] is _original and _items == [7, 4], (
        "append 修改的是同一份列表，不必替换元组。"
    )
