import sys as _sys
import tracemalloc as _memory

assert (
    isinstance(answer, str)
    and "内存" in answer
    and any(word in answer for word in ("省", "少", "低", "小", "节约", "降低"))
), "生成器按需产出数据，想想这会怎样影响内存占用。"
assert total == 999000, "请保留 big_sum(1000) 的计算结果。"
for _n in (0, 1, 17):
    assert big_sum(_n) == _n * (_n - 1), "检查 range 的边界和每项翻倍后的总和。"


# 确认求和时确实消费了生成器表达式，同时排除先用 list 收集全部结果的写法。
_used_generator = False


def _observe(frame, event, arg):
    global _used_generator
    if (
        event == "call"
        and frame.f_code.co_name == "<genexpr>"
        and frame.f_code.co_filename.endswith("interview_basics07.py")
    ):
        _used_generator = True


_profile = _sys.getprofile()
_memory.start()
_memory.reset_peak()
_baseline, _ = _memory.get_traced_memory()
_sys.setprofile(_observe)
try:
    _value = big_sum(50000)
    _, _peak = _memory.get_traced_memory()
finally:
    _sys.setprofile(_profile)
    _memory.stop()

assert _value == 50000 * 49999, "输入变大后，求和结果仍应正确。"
assert _used_generator and _peak - _baseline < 128 * 1024, (
    "请把生成器表达式直接交给 sum，避免一次性生成完整列表。"
)
