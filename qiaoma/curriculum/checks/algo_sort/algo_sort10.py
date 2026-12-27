with _check_cases.case("基础示例"):
    assert age_sort([25, 3, 88, 25, 3]) == [3, 3, 25, 25, 88]
    assert age_sort([]) == []
    assert age_sort([0, 130]) == [0, 130]

with _check_cases.case("重复边界值"):
    assert age_sort([130, 0, 1, 0, 130]) == [0, 0, 1, 130, 130], "0 和 130 都是合法年龄。"
