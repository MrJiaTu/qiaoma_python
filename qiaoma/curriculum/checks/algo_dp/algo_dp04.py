with _check_cases.case("基础示例"):
    assert coin_change([1, 2, 5], 11) == 3
    assert coin_change([2], 3) == -1
    assert coin_change([1], 0) == 0

with _check_cases.case("贪心选择并非最优"):
    assert coin_change([1, 3, 4], 6) == 2, "6 可以由两枚 3 凑出。"
    assert coin_change([5, 3], 7) == -1
