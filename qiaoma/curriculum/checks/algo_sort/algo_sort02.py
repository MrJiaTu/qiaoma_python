with _check_cases.case("基础示例"):
    assert quick_sort([3, 1, 2]) == [1, 2, 3]
    assert quick_sort([2, 2, 2]) == [2, 2, 2], "重复元素不能丢"
    assert quick_sort([]) == []

with _check_cases.case("重复值分布在两侧"):
    assert quick_sort([0, -1, 2, -1, 0, 5]) == [-1, -1, 0, 0, 2, 5], "注意保留和基准相等的元素。"

if hasattr(_check_cases, "measure_comparisons"):
    with _check_cases.case("手写排序步骤"):
        _values = [9, -4, 2, 1, 8, 3, 2, 0, -5]
        _result, _ = _check_cases.measure_comparisons(quick_sort, _values, handwritten=True)
        assert _result == sorted(_values), "请核对负数和重复值的顺序。"
