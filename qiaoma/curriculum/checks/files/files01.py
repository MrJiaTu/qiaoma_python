from pathlib import Path as _Path

_ledger = _Path("ledger.txt")
with _check_cases.case("创建账本"):
    assert _ledger.is_file(), "请在当前目录创建 ledger.txt。"

with _check_cases.case("首笔记录"):
    assert _ledger.read_text(encoding="utf-8") == "8月20日 午餐 25元", (
        "写入指定的日期、项目和金额，并在写完后关闭文件。"
    )
