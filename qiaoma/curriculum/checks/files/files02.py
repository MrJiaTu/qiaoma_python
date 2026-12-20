from pathlib import Path as _Path

with _check_cases.case("写入菜单"):
    assert _Path("menu.txt").read_text(encoding="utf-8") == "今日特价：宫保鸡丁", (
        "请先把今日特价写入 menu.txt。"
    )

with _check_cases.case("立即读回"):
    assert text == "今日特价：宫保鸡丁", "写完后将文件指针移回开头，或重新打开文件。"

with _check_cases.case("更换菜单"):
    _special = "今日特价：番茄蛋面"
    assert _check_cases.replay_file("menu.txt", _special)["text"] == _special, (
        "text 应来自菜单文件的实际读取结果。"
    )
