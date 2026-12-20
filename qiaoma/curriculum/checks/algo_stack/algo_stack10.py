for _nums, _k, _answer in (
    ([10, 3, 5, 7], 2, True),
    ([1, 2, 3], 5, False),
    ([1, 1], 0, True),
    ([3], 0, False),
    ([7, 9, 1], 6, True),
    ([-4, 0, -1], 3, True),
):
    assert has_pair_with_diff(_nums, _k) is _answer, (
        "两个位置必须不同，较大的数也可能先出现。"
    )

_nums = list(range(0, 800, 2))
assert (
    _check_linear(
        has_pair_with_diff, (_nums, 3), "用集合记录已出现的数，避免两两枚举。"
    )
    is False
), "全为偶数时，两数之差不可能是奇数。"
