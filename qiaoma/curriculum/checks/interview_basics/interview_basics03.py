with _check_cases.case("相等的两个列表"):
    assert value_equal is True, "a 和 b 的内容相等。"
    assert identity_equal is False, "a 和 b 是分别创建的两个对象。"

with _check_cases.case("内容不同"):
    _other = _check_cases.replay({"b": [4]})
    assert _other["value_equal"] is False and _other["identity_equal"] is False, "试着让 b 的内容和 a 不同。"

with _check_cases.case("同一列表的两个名字"):
    _shared = [1, 2]
    _same = _check_cases.replay({"a": _shared, "b": _shared})
    assert _same["value_equal"] is True and _same["identity_equal"] is True, "若 a 和 b 指向同一份列表，内容和身份都相同。"
