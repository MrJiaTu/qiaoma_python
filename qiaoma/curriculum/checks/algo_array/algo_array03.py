with _check_cases.case("短板与间距"):
    for _sample, _expected in (
        ([1, 8, 6, 2, 5, 4, 8, 3, 7], 49),
        ([1, 1], 1),
        ([1, 7, 2, 9, 4], 14),
        ([0, 0, 0], 0),
        ([5, 1, 1, 5], 15),
    ):
        assert max_area(_sample) == _expected, "检查两块板之间的距离和较短板的高度。"

with _check_cases.case("不足两块板"):
    assert max_area([]) == 0 and max_area([6]) == 0, "不能围成容器时面积为 0。"

with _check_cases.case("长数组的双指针"):
    _heights = [10] + [i % 10 for i in range(255)] + [10]
    assert _check_linear(
        max_area, (_heights,), "尝试从两端移动指针，避免枚举每一对板。"
    ) == 2560, "别漏掉首尾两块板组成的容器。"
