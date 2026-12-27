with _check_cases.case("绝对差"):
    for _nums, _k, _answer in (
        ([10, 3, 5, 7], 2, True),
        ([1, 2, 3], 5, False),
        ([7, 9, 1], 6, True),
        ([-4, 0, -1], 3, True),
    ):
        assert has_pair_with_diff(_nums, _k) is _answer, "较大的数也可能先出现。"

with _check_cases.case("零差需要两个位置"):
    assert has_pair_with_diff([1, 1], 0) is True, "相同的值可以出现在不同位置。"
    assert has_pair_with_diff([3], 0) is False, "一个数不能与它自己配对。"

with _check_cases.case("负的目标差"):
    assert has_pair_with_diff([1, 3], -2) is False, "绝对差不可能为负数。"

with _check_cases.case("一次遍历"):
    _nums = list(range(0, 800, 2))
    assert _check_linear(
        has_pair_with_diff, (_nums, 3), "用集合记录已出现的数，避免两两枚举。"
    ) is False, "全为偶数时，两数之差不可能是奇数。"
