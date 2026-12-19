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


_profile = _sys.getprofile()
_sys.setprofile(_reject_search)
try:
    for _text, _pattern, _expected in (
        ("sadbutsad", "sad", 0),
        ("leetcode", "leeto", -1),
        ("a", "", 0),
        ("", "a", -1),
        ("aaab", "aab", 1),
        ("python", "on", 4),
        ("你好你好呀", "好你", 1),
    ):
        assert str_str(_Text(_text), _pattern) == _expected, (
            "请返回首次匹配的位置，检查空目标串、重复字符和最后一个起点。"
        )
finally:
    _sys.setprofile(_profile)
