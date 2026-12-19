import sys as _sys

for _sample, _expected in (
    ([1, 8, 6, 2, 5, 4, 8, 3, 7], 49),
    ([1, 1], 1),
    ([1, 7, 2, 9, 4], 14),
    ([0, 0, 0], 0),
    ([5, 1, 1, 5], 15),
):
    assert max_area(_sample) == _expected, "检查两块板之间的距离和较短板的高度。"

# 等高板之间插入低板，最大面积只取决于两端。限制执行步数而非循环写法。
_heights = [10] + [i % 10 for i in range(255)] + [10]
_steps = 0


def _count_steps(frame, event, arg):
    global _steps
    if event == "line" and frame.f_code.co_filename.endswith("algo_array03.py"):
        _steps += 1
        assert _steps <= 32 * len(_heights), "尝试从两端移动指针，避免枚举每一对板。"
    return _count_steps


_trace = _sys.gettrace()
_sys.settrace(_count_steps)
try:
    assert max_area(_heights) == 2560, "别漏掉首尾两块板组成的容器。"
finally:
    _sys.settrace(_trace)
