from contextlib import suppress as _suppress
from unittest.mock import patch as _patch

with _check_cases.case("缓存不存在"):
    assert status == "忽略", "文件不存在时，应在 with 块外更新状态。"

with _check_cases.case("使用 suppress 处理缺失"):
    _missing = FileNotFoundError()
    _exit = _suppress.__exit__
    _caught = []

    def _observe_exit(manager, kind, error, traceback):
        handled = _exit(manager, kind, error, traceback)
        if error is _missing and handled:
            _caught.append(error)
        return handled

    with (
        _patch("os.remove", side_effect=_missing),
        _patch("os.unlink", side_effect=_missing),
        _patch.object(_suppress, "__exit__", _observe_exit),
    ):
        _check_cases.replay()
    assert _caught, "请用 with suppress(FileNotFoundError) 包住删除文件的操作。"

with _check_cases.case("权限不足"):
    _fault = PermissionError("不能删除")
    with _patch("os.remove", side_effect=_fault), _patch("os.unlink", side_effect=_fault):
        try:
            _check_cases.replay()
        except PermissionError as _error:
            assert _error is _fault, "应保留原始权限异常。"
        else:
            raise AssertionError("只忽略文件不存在，让权限不足等错误继续向外传递。")
