"""在仓库以外安装并运行本地构建的 wheel 和 sdist。仅用于可信的项目产物。"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tarfile
import venv
import zipfile
from email.parser import BytesParser
from pathlib import Path
from tempfile import TemporaryDirectory


def check_files(names: set[str], license_path: str) -> None:
    if license_path not in names:
        raise ValueError(f"缺少许可文件 {license_path}")
    for name in names:
        parts = name.casefold().split("/")
        if (
            set(parts) & {"__pycache__", ".git", ".venv", "drafts", ".qiaoma.lock"}
            or parts[-1].startswith("state-damaged-")
            or name.casefold().endswith(
                (
                    ".pyc",
                    ".pyo",
                    ".png",
                    ".gif",
                    ".zip",
                    "state.json",
                    ".previous.json",
                    "direct_url.json",
                    ".env",
                )
            )
        ):
            raise ValueError(f"意外打包的文件 {name}")
    for folder in ("exercises", "checks", "solutions"):
        prefix = f"qiaoma/curriculum/{folder}/"
        count = sum(n.startswith(prefix) and n.endswith(".py") for n in names)
        if count != 293:
            raise ValueError(f"{prefix} 应有 293 份文件，实际 {count} 份")


def check_source_files(names: set[str], description: str) -> None:
    """源码分发包既能独立安装，也应保留启动器及打包工具的输入。"""
    required = {
        "start.py",
        "start.bat",
        "start.command",
        "docs/brand/qiaoma.ico",
        "tools/build_windows.py",
        "tools/test_windows.py",
        "tools/check_dist.py",
        "tools/audit_curriculum.py",
        "tools/course_report.html",
        "tools/check_upgrade.py",
        "tools/benchmark.py",
        "tools/windows/Qiaoma.cs",
        "tools/windows/README.txt",
        "tools/windows/check_runtime.py",
        "tests/conftest.py",
        "tests/test_windows_portable.py",
        "tests/test_course_audit.py",
        "tests/test_course_cases.py",
        "tests/test_backup_ui.py",
        "tests/test_solutions.py",
    }
    if missing := required - names:
        raise ValueError(f"源码分发包缺少文件 {sorted(missing)}")
    if {name for name in names if name.endswith(".md")} != {"docs/pypi.md"}:
        raise ValueError(
            "源码分发包应只包含独立的 docs/pypi.md，不应混入缺少图片的图集或首页"
        )
    # PyPI 不会为项目介绍解析仓库相对路径。
    for target in re.findall(r'(?:\]\(|(?:href|src)=["\'])([^)"\']+)', description):
        if not target.startswith("https://"):
            raise ValueError(f"项目介绍中的链接应使用完整的 HTTPS 地址 {target}")


def check_install(
    archive: Path, version: str, answer: bytes, wheelhouse: Path | None = None
) -> None:
    print(f"验证 {archive.name}", flush=True)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = root / "env"
        venv.create(env, with_pip=True)
        scripts = env / ("Scripts" if os.name == "nt" else "bin")
        python = scripts / ("python.exe" if os.name == "nt" else "python")
        cli = scripts / ("qiaoma.exe" if os.name == "nt" else "qiaoma")
        workspace = root / "我的 练习"
        home = root / "home"
        home.mkdir()

        def run(*args: str | Path, capture: bool = False) -> str | None:
            return subprocess.run(
                args,
                cwd=root,
                check=True,
                env={
                    **os.environ,
                    "HOME": str(home),
                    "USERPROFILE": str(home),
                    "PYTHONPATH": "",
                    "PYTHONUTF8": "1",
                },
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE if capture else None,
                encoding="utf-8",
                timeout=240,
            ).stdout

        offline = ("--no-index", "--find-links", wheelhouse) if wheelhouse else ()
        run(
            python,
            "-I",
            "-m",
            "pip",
            "--isolated",
            "--disable-pip-version-check",
            "--no-input",
            "install",
            "--quiet",
            "--no-cache-dir",
            *offline,
            archive,
        )
        run(python, "-m", "pip", "check")
        for entry in ((cli,), (python, "-I", "-m", "qiaoma")):
            result = run(*entry, "--version", capture=True)
            if not result or result.strip() != f"qiaoma {version}":
                raise ValueError(f"版本与文件名不匹配 {result!r}")
        run(cli, "init", "--path", home / ".qiaoma")
        run(cli, "init", "--path", workspace)
        run(cli, "-w", workspace, "doctor")
        path = workspace / "exercises/variables/variables01.py"
        path.write_bytes(answer)
        run(cli, "-w", workspace, "run", "variables01")
        run(cli, "-w", workspace, "update-course")
        run(cli, "-w", workspace, "start")
        state = json.loads((workspace / "state.json").read_text(encoding="utf-8"))
        if "variables01" not in state["completed"] or path.read_bytes() != answer:
            raise ValueError("更新课程后未保留首题进度或答案")
        if (home / ".qiaoma/state.json").exists():
            raise ValueError("自选目录的进度被写到默认工作区")
        result = run(cli, "-w", workspace, "next", capture=True)
        if not result or not any(
            "-w" in line and str(workspace) in line and "run variables02" in line
            for line in result.splitlines()
        ):
            raise ValueError(f"续学命令应保留自选目录并指向第二题 {result!r}")
        result = run(cli, "-w", workspace, "route", capture=True)
        if not result or "variables02" not in result or "variables03" in result:
            raise ValueError("学习路径没有指向可继续的第二题")
        backup = root / "备份 [1].zip"
        restored = root / "还原 & 复习"
        run(cli, "-w", workspace, "backup", "--output", backup)
        preview = run(cli, "restore", backup, "--preview", capture=True)
        if not preview or "仅预览" not in preview or "通过 1/293 题" not in preview:
            raise ValueError(f"备份预览没有显示首题通过记录 {preview!r}")
        run(cli, "restore", backup, "--path", restored)
        for relative in (
            "state.json",
            "exercises/variables/variables01.py",
            "info.toml",
        ):
            if (restored / relative).read_bytes() != (
                workspace / relative
            ).read_bytes():
                raise ValueError(f"还原后文件内容有变化 {relative}")
        run(cli, "-w", restored, "doctor")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path, help="只含一个版本的发行目录")
    parser.add_argument(
        "--wheelhouse", type=Path, help="使用预下载的依赖和构建工具，禁用网络索引"
    )
    args = parser.parse_args()
    dist = args.dist.resolve()
    wheelhouse = args.wheelhouse.resolve(strict=True) if args.wheelhouse else None
    wheels = list(dist.glob("*.whl"))
    sources = list(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1:
        parser.error("请提供只包含一个 wheel 和一个 sdist 的目录")
    wheel, sdist = wheels[0], sources[0]
    package = sdist.name.removesuffix(".tar.gz")
    if not package.startswith("qiaoma-") or wheel.name != f"{package}-py3-none-any.whl":
        raise ValueError("wheel 和 sdist 版本不匹配")
    version = package.removeprefix("qiaoma-")
    with zipfile.ZipFile(wheel) as whl, tarfile.open(sdist) as src:
        check_files(set(whl.namelist()), f"{package}.dist-info/licenses/LICENSE")
        if len(whl.namelist()) != len({n.casefold() for n in whl.namelist()}):
            raise ValueError("wheel 包含同名文件")
        metadata = BytesParser().parsebytes(whl.read(f"{package}.dist-info/METADATA"))
        if metadata.get("Name") != "qiaoma" or metadata.get("Version") != version:
            raise ValueError("wheel 的版本与文件名不一致")
        if len(src.getnames()) != len({n.casefold() for n in src.getnames()}) or any(
            not (item.isfile() or item.isdir()) or item.name.split("/")[0] != package
            for item in src.getmembers()
        ):
            raise ValueError("sdist 的路径、文件类型或文件名重复检查未通过")
        with src.extractfile(f"{package}/PKG-INFO") as source_info:
            source_meta = BytesParser().parsebytes(source_info.read())
        for key in (
            "Name",
            "Version",
            "Requires-Python",
            "Requires-Dist",
            "Provides-Extra",
            "License-Expression",
        ):
            if sorted(metadata.get_all(key, [])) != sorted(
                source_meta.get_all(key, [])
            ):
                raise ValueError(f"wheel 和 sdist 的元数据不一致 {key}")
        answer = whl.read("qiaoma/curriculum/solutions/variables/variables01.py")
        names = {n.removeprefix(f"{package}/") for n in src.getnames()}
        check_files(names, "LICENSE")
        code = {
            name
            for name in whl.namelist()
            if name.startswith("qiaoma/") and not name.endswith("/")
        }
        source = {
            item.name.removeprefix(f"{package}/")
            for item in src.getmembers()
            if item.isfile() and item.name.startswith(f"{package}/qiaoma/")
        }
        if code != source:
            raise ValueError(
                f"wheel 与 sdist 中的源码清单不一致 {sorted(code ^ source)}"
            )
        for name in sorted(code):
            with src.extractfile(f"{package}/{name}") as stream:
                if stream.read().replace(b"\r\n", b"\n") != whl.read(name).replace(
                    b"\r\n", b"\n"
                ):
                    raise ValueError(f"wheel 与 sdist 中的内容不一致 {name}")
        with src.extractfile(f"{package}/docs/pypi.md") as description:
            check_source_files(names, description.read().decode("utf-8"))
    for archive in (wheel, sdist):
        check_install(archive, version, answer, wheelhouse)
    print(f"两种安装包均通过验收 · qiaoma {version}")


if __name__ == "__main__":
    main()
