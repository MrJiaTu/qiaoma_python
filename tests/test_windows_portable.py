"""用最小文件树验证免安装包构建不会打入开发环境。真实 exe 由 Windows CI 验收。"""

import runpy
from pathlib import Path


def test_runtime_is_independent(tmp_path):
    build = runpy.run_path(
        str(Path(__file__).resolve().parents[1] / "tools/build_windows.py")
    )
    source, target = tmp_path / "build", tmp_path / "敲码 体验"
    included = [
        "python.exe",
        "python3.dll",
        "python313.dll",
        "vcruntime140.dll",
        "LICENSE.txt",
        "DLLs/_ssl.pyd",
        "Lib/encodings/utf_8.py",
        "Lib/unittest/mock.py",
    ]
    excluded = [
        "Scripts/pip.exe",
        "Lib/site-packages/local.py",
        "Lib/test/sample.py",
        "Lib/ensurepip/wheel.whl",
        "Lib/__pycache__/old.pyc",
        "DLLs/_testcapi.pyd",
    ]
    for relative in included + excluded:
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"sample")
    build["copy_runtime"](source, target, "python313.dll")
    for relative in included:
        assert (target / relative).read_bytes() == b"sample"
    for relative in excluded:
        assert not (target / relative).exists()
    assert (target / "python313._pth").read_text().splitlines() == [
        ".",
        "DLLs",
        "Lib",
        "Lib\\site-packages",
        "import site",
    ]
