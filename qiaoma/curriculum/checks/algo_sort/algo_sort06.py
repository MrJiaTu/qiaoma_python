with _check_cases.case("基础示例"):
    assert search([4, 5, 6, 7, 0, 1, 2], 0) == 4
    assert search([4, 5, 6, 7, 0, 1, 2], 3) == -1
    assert search([1], 1) == 0
    assert search([3, 1], 1) == 1

with _check_cases.case("边界旋转"):
    assert search([3, 4, 5, 1, 2], 4) == 1
    assert search([1, 2, 3, 4], 4) == 3, "数组也可能保持升序。"
    assert search([], 1) == -1
