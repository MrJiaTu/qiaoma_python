import sys as _sys

# 统计实际递归次数，避免把变量名当成记忆化的证据，也不依赖机器运行速度。
_calls = 0


def _count_calls(frame, event, arg):
    global _calls
    if event == "call" and frame.f_code.co_filename.endswith("algo_dp01.py"):
        _calls += 1
        assert _calls <= 2000, "递归重复计算过多，试着缓存已算出的项，或用动态规划。"


_profile = _sys.getprofile()
_sys.setprofile(_count_calls)
try:
    _a, _b = 0, 1
    for _n in range(51):
        if _n in (0, 1, 2, 7, 10, 19, 32, 50):
            assert fib(_n) == _a, f"请核对第 {_n} 项的值，序列从 0 开始。"
        _a, _b = _b, _a + _b
finally:
    _sys.setprofile(_profile)
