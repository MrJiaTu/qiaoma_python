with _check_cases.case("基础示例"):
    assert rob([2, 7, 9, 3, 1]) == 12
    assert rob([1, 2, 3, 1]) == 4
    assert rob([]) == 0
    assert rob([5]) == 5

with _check_cases.case("跨越奇偶位置"):
    assert rob([5, 1, 1, 5]) == 10, "可以跳过多家，首尾两家可以同时选。"
