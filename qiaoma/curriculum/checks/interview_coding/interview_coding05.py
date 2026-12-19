import math as _math
import sys as _sys

for _x, _n in ((2, 10), (2, -2), (3, 0), (-3, 5), (0, 4), (-2, -3), (1.5, 7)):
    assert _math.isclose(my_pow(_x, _n), _x**_n, rel_tol=1e-9), (
        f"请核对底数 {_x}、指数 {_n} 的结果，注意符号和倒数。"
    )

# 递归和迭代的快速幂都只需少量步骤。用接近 1 的底数避免大指数溢出。
_steps = 0


def _count_steps(frame, event, arg):
    global _steps
    if event == "line" and frame.f_code.co_filename.endswith("interview_coding05.py"):
        _steps += 1
        assert _steps <= 1000, "逐次累乘次数过多，请尝试每轮把指数减半。"
    return _count_steps


_trace = _sys.gettrace()
_sys.settrace(_count_steps)
try:
    for _n in (65537, -32769):
        assert _math.isclose(my_pow(1.00001, _n), 1.00001**_n, rel_tol=1e-9), (
            "再检查大指数的结果，尤其是奇数时多出来的那个因子。"
        )
finally:
    _sys.settrace(_trace)
