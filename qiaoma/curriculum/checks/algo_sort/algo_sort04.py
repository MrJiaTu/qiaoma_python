with _check_cases.case("基础示例"):
    assert binary_search([1, 3, 5, 7, 9], 9) == 4, "别漏掉最后一个元素"
    assert binary_search([1, 3, 5, 7, 9], 1) == 0
    assert binary_search([1, 3, 5], 4) == -1
    assert binary_search([], 1) == -1

with _check_cases.case("区间内外"):
    assert binary_search([-2, 0, 1, 5], 0) == 1
    assert binary_search([2], 1) == -1 and binary_search([2], 3) == -1, "找不到时返回 -1。"

if hasattr(_check_cases, "measure_comparisons"):
    with _check_cases.case("二分缩小范围"):
        _index, _count = _check_cases.measure_comparisons(binary_search, range(4096), 4094)
        assert _index == 4094, "长数组也要找准目标的位置。"
        assert _count <= 256, "每次排除一半候选位置，避免逐个查找。"
