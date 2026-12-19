from contextlib import suppress as _suppress
from runpy import run_path as _run_path
from unittest.mock import patch as _patch

assert status == "忽略", "文件不存在时，应在 with 块外把状态更新为“忽略”。"

# 重放一次删除操作，确认正是 suppress 接住了这次异常，且不会吞掉权限错误。
_missing = FileNotFoundError()
_exit = _suppress.__exit__
_caught = []


def _observe_exit(manager, kind, error, traceback):
    handled = _exit(manager, kind, error, traceback)
    if error is _missing and handled:
        assert not _exit(manager, PermissionError, PermissionError(), None), (
            "只忽略 FileNotFoundError，权限不足等其他异常仍应抛出。"
        )
        _caught.append(error)
    return handled


with (
    _patch("os.remove", side_effect=_missing),
    _patch("os.unlink", side_effect=_missing),
    _patch.object(_suppress, "__exit__", _observe_exit),
):
    _run_path("exercises/context/context05.py", run_name=__name__)

assert _caught, "请用 with suppress(FileNotFoundError) 包住删除文件的操作。"
