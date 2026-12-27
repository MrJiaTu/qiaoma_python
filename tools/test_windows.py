"""验收自己构建的 Windows 压缩包。只在临时目录中创建进度及答案。"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def check_bundle(bundle: ZipFile, expected: str, wheel: Path | None = None) -> None:
    names = set(bundle.namelist())
    if len({name.casefold() for name in names}) != len(bundle.namelist()):
        raise ValueError("免安装包有重名文件")
    required = {
        "Qiaoma/Qiaoma.exe",
        "Qiaoma/README.txt",
        "Qiaoma/versions.txt",
        "Qiaoma/LICENSE",
        "Qiaoma/runtime/LICENSE.txt",
        "Qiaoma/runtime/python.exe",
        "Qiaoma/runtime/vcruntime140.dll",
        "Qiaoma/runtime/Lib/site-packages/qiaoma/curriculum/info.toml",
    }
    if missing := required - names:
        raise ValueError(f"免安装包缺少 {sorted(missing)}")
    for member in bundle.infolist():
        name = member.filename
        parts = name.split("/")
        lowered = {part.casefold() for part in parts}
        if (
            parts[0] != "Qiaoma"
            or member.orig_filename != name
            or stat.S_IFMT(member.external_attr >> 16) not in (0, stat.S_IFREG)
            or lowered & {"", ".", ".."}
            or any(c in '<>:"\\|?*' or ord(c) < 32 for c in name)
            or any(
                part.endswith((".", " "))
                or re.fullmatch(
                    r"con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³]|conin\$|conout\$",
                    part.split(".", 1)[0].rstrip(),
                )
                for part in lowered
            )
            or lowered
            & {
                "__pycache__",
                ".git",
                "drafts",
                "state.json",
                ".qiaoma.lock",
                "direct_url.json",
                "sitecustomize.py",
                "usercustomize.py",
                ".env",
                "ensurepip",
            }
            or name.casefold().endswith((".pyc", ".pyo", ".previous.json", ".pth"))
            or parts[-1].casefold().startswith("state-damaged-")
        ):
            raise ValueError(f"免安装包中不应含有 {name}")
    versions = bundle.read("Qiaoma/versions.txt").decode("utf-8").splitlines()
    prefix = f"qiaoma-{expected}-py3-none-any.whl SHA256 "
    digests = [
        line.removeprefix(prefix) for line in versions if line.startswith(prefix)
    ]
    if (
        f"qiaoma=={expected}" not in versions
        or len(digests) != 1
        or not re.fullmatch("[a-f0-9]{64}", digests[0])
    ):
        raise ValueError("免安装包缺少对应的版本和输入 wheel 摘要")
    if wheel is not None:
        if sha256(wheel.read_bytes()).hexdigest() != digests[0]:
            raise ValueError("免安装包与同目录 wheel 的 SHA256 摘要不一致")
        # versions.txt 只记录输入包。还要逐个核对 pip 安装后真正装入 ZIP 的文件。
        site = "Qiaoma/runtime/Lib/site-packages/"
        installed = {
            n.removeprefix(site) for n in names if n.startswith(site + "qiaoma/")
        }
        with ZipFile(wheel) as original:
            expected_files = {
                n
                for n in original.namelist()
                if n.startswith("qiaoma/") and not n.endswith("/")
            }
            if installed != expected_files:
                raise ValueError(
                    f"免安装版与 wheel 内容不一致 {sorted(installed ^ expected_files)}"
                )
            for name in sorted(installed):
                if bundle.read(site + name) != original.read(name):
                    raise ValueError(f"免安装版与 wheel 内容不一致 {name}")


def signature_report(record: dict, expected_signer: str | None = None) -> str:
    """报告 Windows 检查结果。只有指定了已核实的证书才做签名验收。"""
    status = record.get("status")
    if status == "NotSigned":
        if expected_signer is not None:
            raise ValueError("启动器未签名，无法通过签名验收")
        return "Qiaoma.exe 未签名 · 本次只验收免安装包"
    if status != "Valid":
        raise ValueError(f"启动器签名状态异常 {status}")
    actual = record.get("thumbprint") or ""
    if not re.fullmatch(r"[a-fA-F0-9]{40}", actual):
        raise ValueError("无法读取启动器的签名证书指纹")
    if expected_signer is None:
        return f"Qiaoma.exe 检测到签名，尚未核对预期签名者 · {actual}"
    if actual.upper() != expected_signer.upper():
        raise ValueError("签名证书与预期指纹不一致")
    if record.get("timestamp") is not True:
        raise ValueError("启动器缺少时间戳证书")
    return "Qiaoma.exe 签名状态有效，证书指纹一致，已检测到时间戳证书"


def read_signature(exe: Path) -> dict:
    """只读检查启动器，不运行它，不申请签名。路径通过环境变量传递。"""
    powershell = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    query = """
    $ErrorActionPreference = 'Stop'
    $sig = Get-AuthenticodeSignature -LiteralPath $env:QIAOMA_VERIFY_LAUNCHER
    [pscustomobject]@{
        status = $sig.Status.ToString()
        thumbprint = $sig.SignerCertificate.Thumbprint
        timestamp = $null -ne $sig.TimeStamperCertificate
    } | ConvertTo-Json -Compress
    """
    result = subprocess.run(
        [powershell, "-NoProfile", "-NonInteractive", "-Command", query],
        # 从 PowerShell 7 经 Python 启动 5.1 时，不能混用宿主的同名模块。
        env={
            **os.environ,
            "PSModulePath": str(powershell.parent / "Modules"),
            "QIAOMA_VERIFY_LAUNCHER": str(exe.resolve(strict=True)),
        },
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        check=True,
        timeout=60,
    )
    return json.loads(result.stdout)


def verify(
    archive: Path, screenshot: Path, *, expected_signer: str | None = None
) -> None:
    if (
        screenshot.suffix.lower() != ".svg"
        or screenshot.exists()
        or screenshot.is_symlink()
    ):
        raise ValueError("欢迎页需要尚未创建的 SVG 文件，请换一个新路径")
    with TemporaryDirectory() as folder:
        root = Path(folder) / "敲码 免安装"
        expected = archive.name.removeprefix("qiaoma-").removesuffix("-windows-x64.zip")
        wheel = archive.with_name(f"qiaoma-{expected}-py3-none-any.whl")
        with ZipFile(archive) as bundle:
            check_bundle(bundle, expected, wheel if wheel.is_file() else None)
            bundle.extractall(root)
        app = root / "Qiaoma"
        exe = app / "Qiaoma.exe"
        print(signature_report(read_signature(exe), expected_signer), flush=True)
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
        if "variables02" not in run(exe, "-w", work, "route"):
            raise RuntimeError("学习路径没有指向下一题")
        backup = home / "备份 [甲] & 乙.zip"
        restored = home / "还原 练习"
        run(exe, "-w", work, "favorite", "variables01")
        run(exe, "-w", work, "backup", "--output", backup)
        preview = run(exe, "restore", backup, "--preview")
        if "仅预览" not in preview or "通过 1/293 题" not in preview:
            raise RuntimeError(f"免安装版备份预览异常 {preview!r}")
        run(exe, "restore", backup, "--path", restored)
        run(exe, "restore", backup, "--path", restored, status=1)
        run(exe, "-w", restored, "doctor")
        for relative in ("state.json", "exercises/variables/variables01.py"):
            if (restored / relative).read_bytes() != (work / relative).read_bytes():
                raise RuntimeError(f"免安装版备份还原后内容有变化 {relative}")
        record = restored / "state.json"
        record.write_bytes(b"{")
        run(exe, "-w", restored, "recover")
        if record.read_bytes() != b"{":
            raise RuntimeError("预览恢复时改动了损坏的原记录")
        run(exe, "-w", restored, "recover", "--yes")
        if json.loads(record.read_bytes()) != state or not list(
            restored.glob("state-damaged-*.json")
        ):
            raise RuntimeError("损坏存档恢复失败，或未保留损坏的原件")
        print("离线启动、中文路径、续学、备份、只读预览和恢复均通过。")

        env.pop("NO_COLOR", None)
        env.update(TERM="xterm-256color", COLORTERM="truecolor", FORCE_COLOR="1")
        screenshot.parent.mkdir(parents=True, exist_ok=True)
        script = Path(__file__).resolve().parent / "windows" / "check_runtime.py"
        print(run(python, "-I", "-X", "utf8", script, screenshot.resolve()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--screenshot", type=Path, default=Path("windows-welcome.svg"))
    parser.add_argument(
        "--expected-signer",
        metavar="证书指纹",
        help="仅用于已签名构建，核对 Windows 返回的签名证书指纹和时间戳证书",
    )
    args = parser.parse_args()
    try:
        verify(args.archive, args.screenshot, expected_signer=args.expected_signer)
    except Exception as error:
        print("::error::" + " ".join(str(error).split())[-1500:])
        raise
