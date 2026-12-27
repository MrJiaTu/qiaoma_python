with _check_cases.case("基础示例"):
    assert bubble_sort([5, 2, 9, 1]) == [1, 2, 5, 9]
    assert bubble_sort([]) == []
    assert bubble_sort([3, 3, 1]) == [1, 3, 3]

with _check_cases.case("保留原列表"):
    _source = [2, -1, 0, 2]
    _result = bubble_sort(_source)
    assert _result == [-1, 0, 2, 2] and _source == [2, -1, 0, 2], "先复制列表，再交换相邻元素。"
    assert _result is not _source

if hasattr(_check_cases, "measure_comparisons"):
    with _check_cases.case("手写排序步骤"):
        _values = [9, -4, 2, 1, 8, 3, 2, 0, -5]
        _result, _ = _check_cases.measure_comparisons(bubble_sort, _values, handwritten=True)
        assert _result == sorted(_values), "请核对负数和重复值的顺序。"
