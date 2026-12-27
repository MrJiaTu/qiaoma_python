with _check_cases.case("最近且严格更大"):
    for _nums, _greater in (
        ([2, 1, 2, 4, 3], [4, 2, 4, -1, -1]),
        ([3, 2, 1], [-1, -1, -1]),
        ([1, 1, 2], [2, 2, -1]),
        ([1, 4, 2, 6], [4, 6, 6, -1]),
    ):
        assert next_greater(_nums) == _greater, "找右边第一个严格更大的数，相等的数不算。"

with _check_cases.case("负数与空数组"):
    assert next_greater([-5, -3, -4, 0]) == [-3, 0, 0, -1], "负数也可能是更大的值。"
    assert next_greater([]) == [], "空输入返回空列表。"

with _check_cases.case("一次弹出多个位置"):
    _nums = list(range(400, 0, -1)) + [401]
    assert _check_linear(
        next_greater, (_nums,), "尝试用单调栈保存还没找到答案的位置，避免逐个向右重新查找。"
    ) == [401] * 400 + [-1], "遇到更大的数时，记得处理所有符合条件的位置。"
