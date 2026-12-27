with _check_cases.case("窗口边界与重复最大值"):
    for _nums, _k, _expected in (
        ([1, 3, -1, -3, 5, 3, 6, 7], 3, [3, 3, 5, 5, 6, 7]),
        ([1, -1], 1, [1, -1]),
        ([-2, -5, -1], 3, [-1]),
        ([5, 5, 1, 0, -2], 2, [5, 5, 1, 0]),
    ):
        assert max_sliding_window(_nums, _k) == _expected, (
            "检查窗口边界，尤其是相同的最大值先后移出窗口时。"
        )

with _check_cases.case("窗口大于数据量"):
    assert max_sliding_window([2, 1], 3) == [] and max_sliding_window([], 1) == [], (
        "没有完整窗口时，返回空列表。"
    )


# 用实际比较次数区分复用窗口信息与逐窗扫描，不限制变量名和切片格式。
_comparisons = 0


def _observe(compare):
    def measured(self, other):
        global _comparisons
        _comparisons += 1
        return compare(self, other)

    return measured


class _Number(int):
    __lt__ = _observe(int.__lt__)
    __le__ = _observe(int.__le__)
    __gt__ = _observe(int.__gt__)
    __ge__ = _observe(int.__ge__)


with _check_cases.case("长窗口线性扫描"):
    _data = [(i * 37) % 173 - 86 for i in range(512)]
    _expected = [max(_data[i : i + 128]) for i in range(len(_data) - 127)]
    assert max_sliding_window(list(map(_Number, _data)), 128) == _expected, (
        "长窗口的结果有误，请检查过期下标是否及时移除。"
    )
    assert _comparisons <= 16 * len(_data), (
        "窗口移动后比较次数过多，尝试用单调队列保留候选项。"
    )
