with _check_cases.case("基础示例"):
    assert quick_sort([3, 1, 2]) == [1, 2, 3]
    assert quick_sort([2, 2, 2]) == [2, 2, 2], "重复元素不能丢"
    assert quick_sort([]) == []

with _check_cases.case("重复值分布在两侧"):
    assert quick_sort([0, -1, 2, -1, 0, 5]) == [-1, -1, 0, 0, 2, 5], "注意保留和基准相等的元素。"
