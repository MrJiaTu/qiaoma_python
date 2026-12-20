from pathlib import Path as _Path

_lines = _Path("duty.txt").read_text(encoding="utf-8").splitlines()
with _check_cases.case("保留早班"):
    assert _lines and _lines[0] == "早班：一切正常", "追加时不能覆盖早班日志。"

with _check_cases.case("追加晚班"):
    assert _lines[1:] == ["晚班：无异常"], (
        "将晚班日志单独写入第二行，检查换行和重复内容。"
    )
