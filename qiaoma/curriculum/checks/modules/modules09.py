from pathlib import Path as _Path
from unittest.mock import patch as _patch

with _check_cases.case("路径拼接"):
    assert _Path(report).as_posix() == "data/report.txt", (
        "请在目录和文件名之间加入路径分隔符。"
    )

with _check_cases.case("更换目录"):
    # 同时兼容 Path("data") / name、Path("data", name) 和最后调用 as_posix()。
    _ConcretePath = type(_Path())

    class _NewPath(_ConcretePath):
        def __new__(cls, *parts):
            if parts and str(parts[0]) == "data":
                return _ConcretePath("报表 目录", *parts[1:])
            return _ConcretePath(*parts)

    with _patch("pathlib.Path", _NewPath):
        _new = _check_cases.replay()["report"]
    assert _Path(_new).as_posix() == "报表 目录/report.txt", (
        "用 pathlib.Path 将目录和文件名拼接起来。"
    )
