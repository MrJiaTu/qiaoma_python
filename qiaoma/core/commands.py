"""生成可在当前终端复制运行的后续命令，不在此处执行。"""

from __future__ import annotations

import sys
from pathlib import Path


def _entrypoint() -> list[str]:
    # 便携包与源码启动器有各自的专用解释器，用户不必全局安装 qiaoma。
    runtime = Path(sys.executable).parent
    portable = runtime.parent / "Qiaoma.exe"
    if sys.platform == "win32" and runtime.name == "runtime" and portable.is_file():
        if portable.parent == Path.cwd():
            return [r".\Qiaoma.exe"]
        return [str(portable)]
    base = Path(sys.prefix).parent
    if base.name == ".qiaoma-run":
        script = base.parent / "start.py"
        python = ["python3"]
        if sys.platform == "win32":
            import shutil

            python = ["py", "-3"] if shutil.which("py") else ["python"]
        return [*python, "start.py" if script.parent == Path.cwd() else str(script)]
    # pytest 等工具也通过 python -m 启动，不能只根据 __main__.py 判断。
    if "-m" in sys.orig_argv:
        position = sys.orig_argv.index("-m")
        if sys.orig_argv[position + 1 : position + 2] in (["qiaoma"], ["qiaoma.cli"]):
            return [sys.orig_argv[0], "-m", "qiaoma"]
    return ["qiaoma"]


def _powershell(arg: str) -> str:
    # 单引号内的美元符、反引号和反斜杠都是字面量。
    if arg and all(c.isascii() and (c.isalnum() or c in "._-\\") for c in arg):
        return arg
    return "'" + arg.replace("'", "''") + "'"


def command(*parts: str, workspace: str | Path | None = None) -> str:
    words = _entrypoint()
    if workspace is not None:
        words.extend(["-w", str(workspace)])
    words.extend(parts)
    if sys.platform == "win32":
        line = " ".join(_powershell(arg) for arg in words)
        return "& " + line if line.startswith("'") else line
    import shlex

    return shlex.join(words)
