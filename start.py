"""从解压好的源码启动敲码。只需本机 Python，首次运行需联网安装依赖。"""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FLAGS = ("-I", "-X", "utf8")


def prepare(project):
    """按解压目录、本机 Python 和包配置隔离环境，不复用学员已有的 .venv。"""
    metadata = project / "pyproject.toml"
    if not metadata.is_file() or not (project / "qiaoma" / "cli.py").is_file():
        raise RuntimeError("未找到完整的敲码源码。请先解压整个压缩包，再启动。")

    base = project / ".qiaoma-run"
    identity = f"{project}\n{sys.base_prefix}\n{sys.version_info[:2]}".encode()
    key = hashlib.sha256(identity + metadata.read_bytes()).hexdigest()[:16]
    env = base / key
    # Windows 的目录联接不一定被 is_symlink 识别。只核对环境目录，
    # Linux 和 macOS 的 venv 可以正常使用指向系统解释器的 bin/python。
    if any(p.is_symlink() or p.resolve() != p.absolute() for p in (base, env)):
        raise RuntimeError("运行目录指向了其他位置。请将源码解压到新的文件夹。")
    python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    ready = env / ".qiaoma-ready"
    if ready.is_file() and python.is_file():
        return str(python)
    try:
        env.mkdir(parents=True)
    except FileExistsError as error:
        raise RuntimeError(
            "运行环境尚未就绪。如果另一个窗口正在安装，请等待安装完成。"
            "若上次安装已中断，请将源码解压到新的文件夹后重试。"
        ) from error

    try:
        print("敲码  1/2  正在创建独立的 Python 环境…", flush=True)
        subprocess.run([sys.executable, *FLAGS, "-m", "venv", str(env)], check=True)
        print("敲码  2/2  正在安装本地课程和依赖，首次启动需要联网…", flush=True)
        subprocess.run(
            [
                str(python),
                *FLAGS,
                "-m",
                "pip",
                "--isolated",
                "--disable-pip-version-check",
                "--no-input",
                "install",
                "--quiet",
                "--editable",
                str(project),
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        )
        ready.touch()
    except BaseException:
        # 只清理本次通过独占 mkdir 创建的半成品，保留所有已有环境。
        shutil.rmtree(env, ignore_errors=True)
        raise
    return str(python)


def main(args):
    # Windows 将输出重定向到日志时可能使用不支持中文的本地代码页。
    # 首次创建环境前就要处理，子进程的 UTF-8 标志不会改变启动器自己的输出。
    for output in (sys.stdout, sys.stderr):
        if output and not output.isatty() and hasattr(output, "reconfigure"):
            output.reconfigure(encoding="utf-8")
    if sys.version_info < (3, 10):  # noqa: UP036  启动器也会被旧版解释器调用。
        print(
            "敲码需要 Python 3.10 或更高版本。请安装新版 Python 后重试。",
            file=sys.stderr,
        )
        return 1
    try:
        python = prepare(ROOT)
        command = [python, *FLAGS, "-m", "qiaoma.cli", *(args or ["start"])]
        return subprocess.run(command, check=False).returncode
    except KeyboardInterrupt:
        return 130
    except subprocess.CalledProcessError as error:
        if error.output:
            print(error.output, file=sys.stderr)
        if "venv" in error.cmd:
            message = "无法创建独立环境。请安装带有 venv 和 pip 的完整 Python 3.10 或更高版本。"
        else:
            message = "安装依赖失败。请确认网络连接，并查看上方 pip 提示后重试。"
    except OSError as error:
        message = f"请确认解压目录可写，并检查本机 Python 安装。{error}"
    except RuntimeError as error:
        message = str(error)
    print(f"敲码启动失败 · {message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
