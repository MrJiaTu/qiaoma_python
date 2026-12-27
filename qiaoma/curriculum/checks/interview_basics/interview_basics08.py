import re as _re
from unicodedata import normalize as _normalize

with _check_cases.case("时间与执行内容"):
    assert isinstance(gil_effect, str) and "同一时刻" in gil_effect and "字节码" in gil_effect, (
        "请用一句话说明限制，包含「同一时刻」和「字节码」。"
    )

with _check_cases.case("单个解释器的线程数"):
    _text = _normalize("NFKC", "".join(gil_effect.split()))
    _one = r"(?<![0-9零〇一二三四五六七八九十百千万])(?:[一1单][个条]?)(?:Python)?线程"
    _negative = (
        r"(?:不止|不只|不仅|并非|不是|不限于|多于|超出)"
        r"(?:只有|只能有?|只允许|有|是|限于)?" + _one
    )
    assert _re.search(_one, _text, _re.I) and not _re.search(_negative, _text, _re.I), (
        "请明确写出同一解释器在同一时刻能执行字节码的线程数量，例如用「几个线程」表达。"
    )
