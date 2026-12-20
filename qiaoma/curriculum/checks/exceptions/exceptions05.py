from pathlib import Path as _Path
from tempfile import TemporaryDirectory as _TemporaryDirectory

with _check_cases.case("缺失时兜底"):
    assert record == "无记录", "文件不存在时应返回「无记录」。"

with _TemporaryDirectory() as _dir:
    _file = _Path(_dir) / "运动 档案.txt"
    with _check_cases.case("更换路径"):
        assert read_health_record(str(_file)) == "无记录", (
            "不存在的其他路径也需要捕获异常。"
        )
    with _check_cases.case("已有档案"):
        _content = "周一 8000 步\n周二 6500 步"
        _file.write_text(_content, encoding="utf-8")
        assert read_health_record(str(_file)) == _content, (
            "路径存在时要返回真实文件内容。"
        )
    with _check_cases.case("空文件"):
        _file.write_text("", encoding="utf-8")
        assert read_health_record(str(_file)) == "", (
            "空文件已存在，读取时得到空字符串。"
        )
