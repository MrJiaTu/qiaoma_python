"""验收自己构建的 Windows 压缩包。只在临时目录中创建进度及答案。"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def verify(archive: Path, screenshot: Path) -> None:
    with TemporaryDirectory() as folder:
        root = Path(folder) / "敲码 免安装"
        with ZipFile(archive) as bundle:
            bundle.extractall(root)
        app = root / "Qiaoma"
        exe = app / "Qiaoma.exe"
        python = app / "runtime" / "python.exe"
        home = root / "体验 用户"
        home.mkdir()
        # 脱离源码目录和 CI 主机的 Python 环境；输入重定向使无参数启动可自动退出。
        system = Path(os.environ["SystemRoot"])
        env = {
            **os.environ,
            "PATH": os.pathsep.join([str(system / "System32"), str(system)]),
            "USERPROFILE": str(home),
            "PYTHONHOME": str(home / "missing"),
            "PYTHONPATH": str(home / "missing"),
        }

        def run(*args: str | Path, status: int = 0) -> str:
            result = subprocess.run(
                args,
                cwd=home,
                check=False,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
            )
            if result.returncode != status:
                raise RuntimeError(
                    f"{args} exited {result.returncode}: {result.stdout} {result.stderr}"
                )
            return result.stdout

        version = run(exe, "--version").strip()
        expected = archive.name.removeprefix("qiaoma-").removesuffix("-windows-x64.zip")
        if version != f"qiaoma {expected}":
            raise RuntimeError(f"Unexpected version: {version!r}")
        run(exe)
        if not (home / ".qiaoma" / "info.toml").is_file():
            raise RuntimeError("Default workspace missing")
        work = home / "练习 & 测试"
        run(exe, "start", "--path", str(work) + "\\")
        print(run(exe, "-w", work, "doctor"))
        run(exe, "-w", work, "run", "variables01", status=1)
        answer = work / "exercises" / "variables" / "variables01.py"
        solution = "card_money = 50\nnoodle_price = 12.5\nbalance = card_money - noodle_price\n"
        answer.write_text(solution, encoding="utf-8")
        print(run(exe, "-w", work, "run", "variables01"))
        run(exe, "-w", work, "update-course")
        run(exe, "start", "--path", work)
        state = json.loads((work / "state.json").read_text(encoding="utf-8"))
        if (
            "variables01" not in state["completed"]
            or answer.read_text(encoding="utf-8") != solution
        ):
            raise RuntimeError("Saved progress or answer lost on restart")
        command = run(exe, "-w", work, "next")
        if not any(
            all(
                word in line
                for word in ("Qiaoma.exe", "-w", str(work), "run variables02")
            )
            for line in command.splitlines()
        ):
            raise RuntimeError(f"Incorrect portable command: {command!r}")
        run(exe, "-w", work / "missing", "run", "variables01", status=1)

        env.pop("NO_COLOR", None)
        env.update(TERM="xterm-256color", COLORTERM="truecolor", FORCE_COLOR="1")
        screenshot.parent.mkdir(parents=True, exist_ok=True)
        script = Path(__file__).resolve().parent / "windows" / "check_runtime.py"
        print(run(python, "-I", "-X", "utf8", script, screenshot.resolve()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--screenshot", type=Path, default=Path("windows-welcome.svg"))
    args = parser.parse_args()
    try:
        verify(args.archive, args.screenshot)
    except Exception as error:
        print("::error::" + " ".join(str(error).split())[-1500:])
        raise
