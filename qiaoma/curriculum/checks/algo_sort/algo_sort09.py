with _check_cases.case("基础示例"):
    assert find_kth([3, 2, 1, 5, 6, 4], 2) == 5
    assert find_kth([3, 2, 3, 1, 2, 4, 5, 5, 6], 4) == 4
    assert find_kth([1], 1) == 1

with _check_cases.case("负数与相同名次值"):
    assert find_kth([-1, -1, -3], 2) == -1, "相同元素也各占一个位置。"
    assert find_kth([-1, -5, -3], 3) == -5
