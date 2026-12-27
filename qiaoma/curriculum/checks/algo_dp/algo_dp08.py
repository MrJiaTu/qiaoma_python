with _check_cases.case("组合不重复"):
    _got = combination_sum([2, 3, 6, 7], 7)
    assert sorted(tuple(sorted(g)) for g in _got) == [(2, 2, 3), (7,)], f"请检查漏选或重复：{_got}"

with _check_cases.case("无解"):
    assert combination_sum([2], 1) == []

with _check_cases.case("无序候选数"):
    _got = combination_sum([5, 2, 3], 8)
    assert sorted(tuple(sorted(g)) for g in _got) == [(2, 2, 2, 2), (2, 3, 3), (3, 5)], "候选数可能没有排序，每个数都能重复使用。"
