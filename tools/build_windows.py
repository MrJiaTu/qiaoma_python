"""在 64 位 Windows 用经过验证的 wheel 和干净的 CPython 构建离线版。"""

from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import sysconfig
from email.parser import BytesParser
from hashlib import sha256
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ROOT / "tools" / "windows"


def wheel_version(wheel: Path) -> str:
    """检查文件名和元数据，避免打入其他项目的 wheel 或错标的版本。"""
    match = re.fullmatch(
        r"qiaoma-([0-9]+\.[0-9]+\.[0-9]+(?:\.dev[0-9]+)?)-py3-none-any\.whl", wheel.name
    )
    if not match:
        raise ValueError("需要敲码的通用 wheel，版本号应为 x.y.z 或 x.y.z.devN")
    version = match.group(1)
    with ZipFile(wheel) as bundle:
        try:
            record = BytesParser().parsebytes(
                bundle.read(f"qiaoma-{version}.dist-info/METADATA")
            )
        except KeyError as error:
            raise ValueError("wheel 缺少与文件名对应的项目元数据") from error
        if record.get("Name") != "qiaoma" or record.get("Version") != version:
            raise ValueError("wheel 文件名与项目元数据不匹配")
        if "qiaoma/curriculum/info.toml" not in bundle.namelist():
            raise ValueError("wheel 缺少课程清单")
    return version


def _check_runtime_path(path: Path) -> None:
    if path.is_symlink() or path.resolve() != path:
        raise ValueError(f"解释器中存在链接，已停止打包 {path.name}")


def _runtime_filter(*patterns: str):
    """先排除无需分发的目录，再检查实际复制的文件，避免跟随目录联接。"""
    exclude = shutil.ignore_patterns(*patterns)

    def ignore(folder, names):
        skipped = exclude(folder, names)
        for name in names:
            if name not in skipped:
                _check_runtime_path(Path(folder) / name)
        return skipped

    return ignore


def copy_runtime(source: Path, runtime: Path, dll: str) -> None:
    """只带运行所需的解释器和标准库，不复制开发环境及其第三方包。"""
    source = source.resolve(strict=True)
    runtime.mkdir()
    for folder in ("DLLs", "Lib"):
        _check_runtime_path(source / folder)
    for filename in ("python.exe", "python3.dll", dll, "LICENSE.txt"):
        _check_runtime_path(source / filename)
        shutil.copyfile(source / filename, runtime / filename)
    for library in source.glob("vcruntime*.dll"):
        _check_runtime_path(library)
        shutil.copyfile(library, runtime / library.name)
    if not (runtime / "vcruntime140.dll").is_file():
        raise FileNotFoundError("Python 安装目录缺少 vcruntime140.dll，无法独立运行")
    shutil.copytree(
        source / "DLLs",
        runtime / "DLLs",
        ignore=_runtime_filter(
            "*.pdb", "*.lib", "_test*", "_tkinter.pyd", "tcl*.dll", "tk*.dll"
        ),
    )
    shutil.copytree(
        source / "Lib",
        runtime / "Lib",
        ignore=_runtime_filter(
            "__pycache__",
            "*.pyc",
            "*.pyo",
            "*.pth",
            "sitecustomize.py",
            "usercustomize.py",
            ".git",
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


def install_wheel(
    wheel: Path, runtime: Path, wheelhouse: Path | None = None
) -> dict[str, str]:
    site = runtime / "Lib" / "site-packages"
    offline = []
    if wheelhouse is not None:
        if not wheelhouse.is_dir():
            raise ValueError("请用 --wheelhouse 指定已下载依赖的目录")
        offline = ["--no-index", "--find-links", str(wheelhouse.resolve())]
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-m",
            "pip",
            "--isolated",
            "--disable-pip-version-check",
            "--no-input",
            "install",
            *offline,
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
    # pip 的 direct_url.json 含开发机用户名和 wheel 绝对路径，随清理后的脚本一并移除。
    for info in site.glob("*.dist-info"):
        (info / "direct_url.json").unlink(missing_ok=True)
        record = info / "RECORD"
        with record.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        with record.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerows(
                row
                for row in rows
                if row
                and (site / row[0]).is_file()
                and (site / row[0]).resolve().is_relative_to(site.resolve())
            )
    return {d.name: d.version for d in metadata.distributions(path=[str(site)])}


def write_bundle(app: Path, output: Path) -> None:
    """以固定文件顺序写出 ZIP，拒绝覆盖同名产物。"""
    try:
        archive = ZipFile(output, "x", compression=ZIP_DEFLATED, compresslevel=9)
    except FileExistsError as error:
        raise ValueError(f"已有同名安装包，请改用新输出目录 {output.name}") from error
    try:
        with archive:
            for path in sorted(app.rglob("*")):
                if path.is_file():
                    if path.is_symlink() or not path.resolve().is_relative_to(
                        app.resolve()
                    ):
                        raise ValueError("打包目录中存在链接，请使用干净的解释器")
                    archive.write(path, path.relative_to(app.parent).as_posix())
    except BaseException:
        output.unlink(missing_ok=True)
        raise


def build(wheel: Path, out: Path, wheelhouse: Path | None = None) -> Path:
    if sysconfig.get_platform() != "win-amd64" or sys.implementation.name != "cpython":
        raise RuntimeError("请使用 Windows x64 版 CPython")
    version = wheel_version(wheel)
    output = out / f"qiaoma-{version}-windows-x64.zip"
    if output.exists():
        raise ValueError(f"已有同名安装包，请改用新输出目录 {output.name}")
    compiler = (
        Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    )
    dll = f"python{sys.version_info.major}{sys.version_info.minor}.dll"
    with TemporaryDirectory() as folder:
        app = Path(folder) / "Qiaoma"
        app.mkdir()
        copy_runtime(Path(sys.base_prefix), app / "runtime", dll)
        packages = install_wheel(wheel, app / "runtime", wheelhouse)
        if packages.get("qiaoma") != version:
            raise ValueError("安装后的敲码版本与输入 wheel 不一致")
        assembly = version.partition(".dev")[0]
        info = Path(folder) / "AssemblyInfo.cs"
        info.write_text(
            f'[assembly: System.Reflection.AssemblyVersion("{assembly}.0")]\n'
            f'[assembly: System.Reflection.AssemblyFileVersion("{assembly}.0")]\n'
            f'[assembly: System.Reflection.AssemblyInformationalVersion("{version}")]',
            encoding="ascii",
        )
        shutil.copyfile(ROOT / "LICENSE", app / "LICENSE")
        preview = " · 本地开发预览版" if ".dev" in version else ""
        (app / "README.txt").write_text(
            f"v{version}{preview}\n\n"
            + (WINDOWS / "README.txt").read_text(encoding="utf-8"),
            encoding="utf-8-sig",
        )
        (app / "versions.txt").write_text(
            f"CPython {sys.version.split()[0]} win-amd64\n"
            f"{wheel.name} SHA256 {sha256(wheel.read_bytes()).hexdigest()}\n"
            + "".join(f"{name}=={value}\n" for name, value in sorted(packages.items())),
            encoding="utf-8",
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
        write_bundle(app, output)
        print(f"SHA256 {sha256(output.read_bytes()).hexdigest()}  {output.name}")
        return output


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    parser.add_argument(
        "--wheelhouse", type=Path, help="只使用此目录中的依赖 wheel，禁用网络索引"
    )
    args = parser.parse_args()
    try:
        print(build(args.wheel, args.out, args.wheelhouse))
    except Exception as error:
        print(f"::error::{error}")
        raise
