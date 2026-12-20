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
from pathlib import Path
from tempfile import TemporaryDirectory


def check_files(names: set[str], license_path: str) -> None:
    if license_path not in names:
        raise ValueError(f"缺少许可文件 {license_path}")
    for name in names:
        if "__pycache__" in name or name.endswith(
            (".pyc", ".pyo", ".png", ".gif", ".zip", "state.json")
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
        "tools/windows/Qiaoma.cs",
        "tools/windows/README.txt",
        "tools/windows/check_runtime.py",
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


def check_install(archive: Path, version: str, answer: bytes) -> None:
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
            ).stdout

        run(python, "-m", "pip", "install", "--quiet", "--no-cache-dir", archive)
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path, help="只含一个版本的发行目录")
    dist = parser.parse_args().dist.resolve()
    wheels = list(dist.glob("*.whl"))
    sources = list(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1:
        parser.error("请提供只包含一个 wheel 和一个 sdist 的目录")
    wheel, sdist = wheels[0], sources[0]
    package = sdist.name.removesuffix(".tar.gz")
    if not package.startswith("qiaoma-") or wheel.name != f"{package}-py3-none-any.whl":
        raise ValueError("wheel 和 sdist 版本不匹配")
    with zipfile.ZipFile(wheel) as whl:
        check_files(set(whl.namelist()), f"{package}.dist-info/licenses/LICENSE")
        answer = whl.read("qiaoma/curriculum/solutions/variables/variables01.py")
    with tarfile.open(sdist) as src:
        names = {n.removeprefix(f"{package}/") for n in src.getnames()}
        check_files(names, "LICENSE")
        with src.extractfile(f"{package}/docs/pypi.md") as description:
            check_source_files(names, description.read().decode("utf-8"))
    for archive in (wheel, sdist):
        check_install(archive, package.removeprefix("qiaoma-"), answer)


if __name__ == "__main__":
    main()
