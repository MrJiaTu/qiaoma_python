with _check_cases.case("基础示例"):
    assert merge_sort([5, 1, 4, 2, 8]) == [1, 2, 4, 5, 8]
    assert merge_sort([1]) == [1]
    assert merge_sort([2, 1]) == [1, 2]

with _check_cases.case("稳定性"):
    class _Number(int):
        pass

    _first, _second = _Number(2), _Number(2)
    _sorted = merge_sort([_first, 3, 1, _second])
    assert _sorted == [1, 2, 2, 3]
    assert _sorted[1] is _first and _sorted[2] is _second, "相等时应保持原来的先后顺序。"
    assert merge_sort([]) == []

if hasattr(_check_cases, "measure_comparisons"):
    with _check_cases.case("手写排序步骤"):
        _values = [9, -4, 2, 1, 8, 3, 2, 0, -5]
        _result, _ = _check_cases.measure_comparisons(merge_sort, _values, handwritten=True)
        assert _result == sorted(_values), "请核对负数和重复值的顺序。"
