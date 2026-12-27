with _check_cases.case("基础示例"):
    assert search([4, 5, 6, 7, 0, 1, 2], 0) == 4
    assert search([4, 5, 6, 7, 0, 1, 2], 3) == -1
    assert search([1], 1) == 0
    assert search([3, 1], 1) == 1

with _check_cases.case("边界旋转"):
    assert search([3, 4, 5, 1, 2], 4) == 1
    assert search([5, 6, 1, 2, 3], 3) == 4, "右半段有序时，最右端也可能是目标。"
    assert search([1, 2, 3, 4], 4) == 3, "数组也可能保持升序。"
    assert search([], 1) == -1

if hasattr(_check_cases, "measure_comparisons"):
    with _check_cases.case("长数组的旋转点"):
        _values = list(range(1300, 4096)) + list(range(1300))
        _index, _count = _check_cases.measure_comparisons(search, _values, 0)
        assert _index == 2796, "即使旋转点远离中间位置，也要找到目标。"
        assert _count <= 256, "每次利用有序的一半缩小范围，避免逐个查找。"
