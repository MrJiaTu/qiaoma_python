"""源码压缩包中的独立启动入口，无须联网即可执行回归测试。"""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def launcher(tmp_path):
    spec = importlib.util.spec_from_file_location("launcher", ROOT / "start.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    script.ROOT = tmp_path / "敲码 体验"
    (script.ROOT / "qiaoma").mkdir(parents=True)
    (script.ROOT / "qiaoma/cli.py").touch()
    (script.ROOT / "pyproject.toml").write_text('version = "1.0.0"')
    return script


def test_first_install_reuses_environment_and_preserves_user_venv(
    launcher, monkeypatch
):
    commands = []
    original = launcher.ROOT / ".venv" / "user"
    original.parent.mkdir()
    original.write_bytes(b"untouched")

    def fake_run(command, **_):
        commands.append(command)
        if "venv" in command:
            path = Path(command[-1])
            exe = path / (
                "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
            )
            exe.parent.mkdir()
            exe.touch()
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert launcher.main([]) == 0
    assert launcher.main(["doctor"]) == 0
    assert launcher.main(["--version"]) == 0
    create, install, start, doctor, version = commands
    assert create[0] == sys.executable and "venv" in create
    assert "pip" in install and install[-1] == str(launcher.ROOT)
    assert install[0] == start[0] == doctor[0] == version[0]
    assert start[-2:] == ["qiaoma.cli", "start"]
    assert doctor[-1] == "doctor" and version[-1] == "--version"
    assert "-I" in start and "utf8" in start
    assert original.read_bytes() == b"untouched"

    (launcher.ROOT / "pyproject.toml").write_text('version = "1.1.0"')
    assert launcher.main([]) == 0
    assert commands[-1][0] != start[0] and Path(start[0]).is_file()


def test_existing_directory_is_not_repurposed(launcher, monkeypatch, capsys):
    def collide(command, **kwargs):
        raise AssertionError("不应执行安装或启动")

    monkeypatch.setattr(subprocess, "run", collide)
    original_mkdir = Path.mkdir

    def concurrent_install(path, *args, **kwargs):
        if path.parent.name == ".qiaoma-run":
            original_mkdir(path, parents=True)
            (path / "data").write_bytes(b"saved")
        original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", concurrent_install)
    assert launcher.main([]) == 1
    assert "尚未就绪" in capsys.readouterr().err
    assert next(launcher.ROOT.rglob("data")).read_bytes() == b"saved"


@pytest.mark.parametrize("step", ["venv", "pip"])
def test_setup_failure_reports_error_and_can_retry(launcher, monkeypatch, capsys, step):
    def fail(command, **kwargs):
        if step in command:
            raise subprocess.CalledProcessError(1, command, output="underlying failure")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fail)
    assert launcher.main([]) == 1
    err = capsys.readouterr().err
    assert "underlying failure" in err and step in err
    assert not list((launcher.ROOT / ".qiaoma-run").iterdir())


def test_incomplete_archive_fails_before_writing(launcher, capsys):
    (launcher.ROOT / "pyproject.toml").rename(launcher.ROOT / "missing.toml")
    assert launcher.main([]) == 1
    assert "解压" in capsys.readouterr().err
    assert not (launcher.ROOT / ".qiaoma-run").exists()


def test_launcher_rejects_linked_environment_directory(
    launcher, tmp_path, directory_link, monkeypatch, capsys
):
    outside = tmp_path / "其他项目"
    outside.mkdir()
    directory_link(launcher.ROOT / ".qiaoma-run", outside)
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: pytest.fail("不应启动安装"))
    assert launcher.main([]) == 1
    assert "其他位置" in capsys.readouterr().err and not list(outside.iterdir())


def test_platform_wrapper_preserves_caller_and_forwards_arguments(tmp_path):
    archive = tmp_path / "敲码 源码"
    workspace = tmp_path / "我的 练习"
    archive.mkdir()
    workspace.mkdir()
    (archive / "start.py").write_text(
        "import json, os, sys\n"
        "print(json.dumps([os.getcwd(), *sys.argv[1:]]))\n"
        "sys.exit(3)\n",
        encoding="utf-8",
    )
    wrapper = "start.bat" if sys.platform == "win32" else "start.command"
    script = shutil.copyfile(ROOT / wrapper, archive / wrapper)
    command = [str(script)] if sys.platform == "win32" else ["sh", str(script)]
    args = ["-w", str(workspace), "doctor"]
    result = subprocess.run(
        [*command, *args],
        cwd=workspace,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 3, result
    folder, *passed = json.loads(result.stdout)
    assert Path(folder).samefile(workspace)
    assert passed == args


def test_launcher_redirected_to_western_codepage(launcher, monkeypatch):
    import io

    stream = io.BytesIO()
    output = io.TextIOWrapper(stream, encoding="cp1252", write_through=True)
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setattr(
        subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 0)
    )
    assert launcher.main(["--version"]) == 0
    assert "正在创建独立的 Python 环境" in stream.getvalue().decode("utf-8")
