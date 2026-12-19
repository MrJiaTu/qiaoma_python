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


# 这组交错数据的每个位置都需要改写，记录真实写入顺序，兼容负下标与切片。
_writes = []


class _Target(list):
    def __setitem__(self, index, value):
        positions = range(len(self))[index]
        _writes.extend(positions if isinstance(index, slice) else [positions])
        super().__setitem__(index, value)


_profile = _sys.getprofile()
_sys.setprofile(_reject_sort)
try:
    _a = _Target([1, 3, 5, 0, 0, 0])
    assert merge(_a, [0, 2, 4]) == _a == list(range(6)), "请直接更新并返回 a。"
    assert _writes == [5, 4, 3, 2, 1, 0], "请从 a 的最后一格开始逐步向前填。"
    for _a, _b, _expected in (
        ([1, 2, 3, 0, 0, 0], [2, 5, 6], [1, 2, 2, 3, 5, 6]),
        ([2, 0], [1], [1, 2]),
        ([0], [], [0]),
        ([0, 0, 0], [-2, 0, 1], [-2, 0, 1]),
        ([-3, 0, 0, 0], [-2, -1], [-3, -2, -1, 0]),
    ):
        assert merge(_a, _b) == _a == _expected, "注意空段、重复值及有效数据中的 0。"
finally:
    _sys.setprofile(_profile)
