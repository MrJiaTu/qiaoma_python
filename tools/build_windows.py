"""在 64 位 Windows 用正式 wheel 和本机 CPython 构建离线版。"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import sysconfig
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ROOT / "tools" / "windows"


def copy_runtime(source: Path, runtime: Path, dll: str) -> None:
    """只带运行所需的解释器和标准库，不复制开发环境及其第三方包。"""
    runtime.mkdir()
    for filename in ("python.exe", "python3.dll", dll, "LICENSE.txt"):
        shutil.copyfile(source / filename, runtime / filename)
    for library in source.glob("vcruntime*.dll"):
        shutil.copyfile(library, runtime / library.name)
    if not (runtime / "vcruntime140.dll").is_file():
        raise FileNotFoundError("Python 安装目录缺少 vcruntime140.dll，无法独立运行")
    shutil.copytree(
        source / "DLLs",
        runtime / "DLLs",
        ignore=shutil.ignore_patterns(
            "*.pdb", "*.lib", "_test*", "_tkinter.pyd", "tcl*.dll", "tk*.dll"
        ),
    )
    shutil.copytree(
        source / "Lib",
        runtime / "Lib",
        ignore=shutil.ignore_patterns(
            "__pycache__",
            "*.pyc",
            "site-packages",
            "test",
            "tests",
            "idlelib",
            "tkinter",
            "turtledemo",
            "ensurepip",
            "venv",
        ),
    )
    # 使用与 DLL 同名的 ._pth。即使判题另启进程也不会读入系统 Python 路径。
    (runtime / Path(dll).with_suffix("._pth")).write_text(
        ".\nDLLs\nLib\nLib\\site-packages\nimport site\n", encoding="ascii"
    )


def install_wheel(wheel: Path, runtime: Path) -> str:
    site = runtime / "Lib" / "site-packages"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--only-binary=:all:",
            "--no-compile",
            "--target",
            str(site),
            str(wheel.resolve(strict=True)),
        ],
        check=True,
    )
    # pip 生成的脚本含构建机的绝对路径，免安装包使用自己的启动器。
    for name in ("Scripts", "bin"):
        if (site / name).is_dir():
            shutil.rmtree(site / name)
    packages = {d.name: d.version for d in metadata.distributions(path=[str(site)])}
    return packages["qiaoma"]


def build(wheel: Path, out: Path) -> Path:
    if sysconfig.get_platform() != "win-amd64" or sys.implementation.name != "cpython":
        raise RuntimeError("请使用 Windows x64 版 CPython")
    compiler = (
        Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    )
    dll = f"python{sys.version_info.major}{sys.version_info.minor}.dll"
    with TemporaryDirectory() as folder:
        app = Path(folder) / "Qiaoma"
        app.mkdir()
        copy_runtime(Path(sys.base_prefix), app / "runtime", dll)
        version = install_wheel(wheel, app / "runtime")
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
            raise ValueError(f"Windows 版本号需要 x.y.z，当前版本为 {version}")
        info = Path(folder) / "AssemblyInfo.cs"
        info.write_text(
            f'[assembly: System.Reflection.AssemblyVersion("{version}.0")]\n'
            f'[assembly: System.Reflection.AssemblyFileVersion("{version}.0")]',
            encoding="ascii",
        )
        shutil.copyfile(ROOT / "LICENSE", app / "LICENSE")
        (app / "README.txt").write_text(
            (WINDOWS / "README.txt").read_text(encoding="utf-8"),
            encoding="utf-8-sig",
        )
        compile_result = subprocess.run(
            [
                str(compiler),
                "/nologo",
                "/codepage:65001",
                "/platform:x64",
                "/target:exe",
                "/optimize+",
                f"/win32icon:{ROOT / 'docs/brand/qiaoma.ico'}",
                f"/out:{app / 'Qiaoma.exe'}",
                str(WINDOWS / "Qiaoma.cs"),
                str(info),
            ],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        )
        if compile_result.returncode:
            raise RuntimeError("csc.exe " + " ".join(compile_result.stdout.split()))
        out.mkdir(exist_ok=True, parents=True)
        name = out / f"qiaoma-{version}-windows-x64"
        return Path(shutil.make_archive(str(name), "zip", folder, app.name))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    try:
        print(build(args.wheel, args.out))
    except Exception as error:
        print(f"::error::{error}")
        raise
