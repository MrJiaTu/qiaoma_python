with _check_cases.case("基础示例"):
    assert lower_bound([1, 2, 2, 2, 3], 2) == 1
    assert lower_bound([1, 2, 2, 2, 3], 3) == 4
    assert lower_bound([1, 2, 2], 0) == 0
    assert lower_bound([1, 1], 1) == 0

with _check_cases.case("目标落在间隙中"):
    assert lower_bound([1, 3, 3], 2) == 1, "不必相等，要找第一个不小于目标的值。"

with _check_cases.case("不存在右侧元素"):
    assert lower_bound([1, 3], 4) == -1, "全部小于目标时返回 -1。"
    assert lower_bound([], 3) == -1
