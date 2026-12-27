import re as _re
import sys as _sys
import tracemalloc as _memory

with _check_cases.case("内存占用"):
    assert isinstance(answer, str), "请用中文简述生成器的优势。"
    _text = "".join(answer.split())
    _less = _re.search(
        r"省|节约|减小|降低|更少|更低|更小|减少|(?:内存|占用|消耗|用量|开销)[较很]?[小低少]|用得少",
        _text,
    )
    _lazy = _re.search(r"(?:不必|无需|不需要|不用|避免).*(?:一次|全|所有|整个|列表)", _text)
    _opposite = _re.search(
        r"(?:不|没|并非)(?:能|会|可以|需要|有|是)?(?:更|较)?(?:节省|省|节约|降低|减少)"
        r"|内存(?:占用)?(?:并)?(?:不|没|并非)(?:是|会|有)?(?:更|较)?[少低小]",
        _text,
    )
    assert "内存" in _text and (_less or _lazy) and not _opposite, (
        "请用包含「内存」的短语说明，相比一次创建列表，按需生成会怎样影响占用？"
    )

with _check_cases.case("求和范围"):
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


with _check_cases.case("按需计算"):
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
