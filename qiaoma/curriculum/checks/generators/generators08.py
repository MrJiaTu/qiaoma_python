from inspect import isgenerator as _isgenerator
from pathlib import Path as _Path
import tracemalloc as _memory

with _check_cases.case("生成器逐行返回"):
    assert result == ["a\n", "b\n", "c\n"], "请保留每行原来的换行符。"
    assert _isgenerator(read_lines("log.txt")), "请使用 yield 逐行返回内容。"

with _check_cases.case("空行与末行"):
    _log = _Path("more.log")
    _log.write_text("第一行\n\n末行", encoding="utf-8")
    assert list(read_lines(str(_log))) == ["第一行\n", "\n", "末行"], (
        "请按传入路径读取，保留空行和原有换行。"
    )
    _log.write_text("", encoding="utf-8")
    assert list(read_lines(str(_log))) == [], "空文件不产生任何行。"

with _check_cases.case("只读第一行"):
    # 读一行时不应分配足以装下整份日志的内存。只跟踪学员读取阶段。
    _line = "x" * 1023 + "\n"
    _big = _Path("long.log")
    _big.write_bytes(_line.encode() * 2048)
    _memory.start()
    try:
        _lines = read_lines(str(_big))
        try:
            assert next(_lines) == _line, "只取一行时也要原样返回。"
            _peak = _memory.get_traced_memory()[1]
        finally:
            _lines.close()
    finally:
        _memory.stop()
    assert _peak < _big.stat().st_size, (
        "只取第一行时已经读入整份日志。请直接遍历文件，避免先 readlines()。"
    )
