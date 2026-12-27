import sys as _sys

_advice = "请手写子串匹配，避免直接调用 find、index 或用 in 搜索目标串。"


class _Text(str):
    def __contains__(self, substring):
        raise AssertionError(_advice)


# 跟踪实际调用，兼容参数改名，也能识别 str.find(...) 或绑定方法的别名。
def _reject_search(frame, event, func):
    if (
        event == "c_call"
        and frame.f_code.co_filename.endswith("interview_coding09.py")
        and func.__name__ in {"find", "index", "rfind", "rindex"}
        and isinstance(func.__self__, str)
    ):
        raise AssertionError(_advice)


def _verify(text, pattern, expected):
    _profile = _sys.getprofile()
    _sys.setprofile(_reject_search)
    try:
        _position = str_str(_Text(text), pattern)
    finally:
        _sys.setprofile(_profile)
    assert type(_position) is int and _position == expected, (
        "请返回首次匹配的整数下标，检查重复字符和最后一个起点。"
    )


with _check_cases.case("首次匹配和重叠"):
    _verify("sadbutsad", "sad", 0)
    _verify("aaab", "aab", 1)
    _verify("aaaa", "aa", 0)

with _check_cases.case("末尾和中文"):
    _verify("python", "on", 4)
    _verify("你好你好呀", "好你", 1)
    _verify("数据", "数据", 0)

with _check_cases.case("空串与找不到"):
    _verify("a", "", 0)
    _verify("", "", 0)
    _verify("", "a", -1)
    _verify("leetcode", "leeto", -1)
    _verify("abc", "abcde", -1)
