with _check_cases.case("重复前缀和"):
    for _nums, _k, _count in (
        ([1, 1, 1], 2, 2),
        ([1, -1, 1, -1], 0, 4),
        ([0, 0, 0], 0, 6),
        ([-1, -2, 1, 0], -2, 3),
    ):
        assert subarray_sum(_nums, _k) == _count, "相同的前缀和可能出现多次，每次都要计入。"

with _check_cases.case("空数组与单个元素"):
    for _nums, _k, _count in (([], 0, 0), ([1], 0, 0), ([3], 3, 1), ([0], 0, 1)):
        _answer = subarray_sum(_nums, _k)
        assert type(_answer) is int and _answer == _count, (
            "只统计非空区间，从第一项开始的区间也要算。请返回整数个数。"
        )

with _check_cases.case("长序列"):
    _nums = [1, -1] * 200
    assert _check_linear(
        subarray_sum, (_nums, 0), "用字典累计前缀和出现次数，避免逐一枚举区间。"
    ) == 40000, "请检查重复出现的前缀和有没有漏计。"
