import os as _os
from pathlib import Path as _Path
from tempfile import TemporaryDirectory as _TemporaryDirectory

with _check_cases.case("缺少档案"):
    assert status == "待建档", "文件不存在时应提示待建档。"

with _check_cases.case("已有档案"):
    _cwd = _Path.cwd()
    with _TemporaryDirectory() as _folder:
        try:
            _os.chdir(_folder)
            _Path("health档案.txt").touch()
            assert _check_cases.replay()["status"] == "已建档", (
                "检查存在和不存在两个分支。空文件也表示已建档。"
            )
        finally:
            _os.chdir(_cwd)
