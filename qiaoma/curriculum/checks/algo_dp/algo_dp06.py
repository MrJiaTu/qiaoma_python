with _check_cases.case("基础示例"):
    assert lis([10, 9, 2, 5, 3, 7, 101, 18]) == 4
    assert lis([0, 1, 0, 3, 2, 3]) == 4
    assert lis([7, 7, 7]) == 1
    assert lis([]) == 0

with _check_cases.case("严格递增"):
    assert lis([-3, -2, -2, -1, 0, -4]) == 4, "相等的数不能延长序列，最长序列也不一定在末尾结束。"
