with _check_cases.case("基础示例"):
    assert sorted(intersection([1, 2, 2, 1], [2, 2])) == [2]
    assert sorted(intersection([4, 9, 5], [9, 4, 9, 8, 4])) == [4, 9]
    assert intersection([1], [2]) == []

with _check_cases.case("负数与空数组"):
    assert sorted(intersection([-3, -3, 0], [0, 0, -3])) == [-3, 0]
    assert intersection([], [1]) == []
