import sys as _sys


def _reject_sort(frame, event, func):
    if (
        event == "c_call"
        and frame.f_code.co_filename.endswith("algo_array08.py")
        and (
            func is sorted
            or (func.__name__ == "sort" and isinstance(func.__self__, list))
        )
    ):
        raise AssertionError("两段数据已经有序，请用双指针从后往前合并，避免重新排序。")


_returned_original = []


def _merge(a, b):
    _profile = _sys.getprofile()
    _sys.setprofile(_reject_sort)
    try:
        result = merge(a, b)
    finally:
        _sys.setprofile(_profile)
    _returned_original.append(result is a)
    return a


# 交错数据的每个位置都需要改写，兼容负下标与切片。
_writes = []


class _Target(list):
    def __setitem__(self, index, value):
        positions = range(len(self))[index]
        _writes.extend(positions if isinstance(index, slice) else [positions])
        super().__setitem__(index, value)


with _check_cases.case("合并重复值"):
    _a = [1, 2, 3, 0, 0, 0]
    _merge(_a, [2, 5, 6])
    assert _a == [1, 2, 2, 3, 5, 6], "合并后保留两个列表中的重复值。"

with _check_cases.case("从后向前写入"):
    _a = _Target([1, 3, 5, 0, 0, 0])
    assert _merge(_a, [0, 2, 4]) == list(range(6)), "请直接更新并返回 a。"
    assert _writes == [5, 4, 3, 2, 1, 0], "请从 a 的最后一格开始逐步向前填。"

with _check_cases.case("空段和有效的零"):
    for _a, _b, _expected in (
        ([2, 0], [1], [1, 2]),
        ([], [], []),
        ([0], [], [0]),
        ([0, 0, 0], [-2, 0, 1], [-2, 0, 1]),
        ([-3, 0, 0, 0], [-2, -1], [-3, -2, -1, 0]),
    ):
        assert _merge(_a, _b) == _expected, "请用 b 的长度区分占位和实际数据中的 0。"

with _check_cases.case("返回原列表"):
    assert _returned_original and all(_returned_original), (
        "请始终修改并返回传入的 a，空列表也一样，不要返回副本。"
    )
