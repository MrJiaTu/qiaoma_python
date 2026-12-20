import ast as _ast
from pathlib import Path as _Path

with _check_cases.case("写入内容"):
    assert _Path("note.txt").read_text(encoding="utf-8") == "记得带伞", (
        "确认内容写入了 note.txt，并在写完后关闭文件。"
    )

with _check_cases.case("自动关闭"):
    assert closed is True, "请在离开 with 块后检查文件的 closed 属性。"
    assert any(isinstance(n, _ast.With) for n in _ast.walk(_check_cases.tree())), (
        "请用 with 管理文件，让它在退出代码块时自动关闭。"
    )
