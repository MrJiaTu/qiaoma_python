with _check_cases.case("基础示例"):
    assert bubble_sort([5, 2, 9, 1]) == [1, 2, 5, 9]
    assert bubble_sort([]) == []
    assert bubble_sort([3, 3, 1]) == [1, 3, 3]

with _check_cases.case("保留原列表"):
    _source = [2, -1, 0, 2]
    _result = bubble_sort(_source)
    assert _result == [-1, 0, 2, 2] and _source == [2, -1, 0, 2], "先复制列表，再交换相邻元素。"
    assert _result is not _source
