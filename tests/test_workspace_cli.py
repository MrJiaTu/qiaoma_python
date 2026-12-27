"""检查打印出来的下一步能复用原入口、原学习目录，不会改到另一个目录。"""

from __future__ import annotations

import shlex
import sys
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from qiaoma.cli import main
from qiaoma.core import commands
from qiaoma.core.manifest import load_manifest
from qiaoma.core.state import State


@pytest.mark.parametrize("abbreviation", ["--y", "--ye"])
@pytest.mark.parametrize("parts", [["reset", "variables01"], ["recover"]])
def test_confirmation_cannot_be_abbreviated(workspace, parts, abbreviation, capsys):
    answer = workspace / "exercises/variables/variables01.py"
    answer.write_bytes(b"my_answer = True\n")
    progress = workspace / "state.json"
    progress.write_bytes(b'{"completed":["variables01"]}')
    if parts == ["recover"]:
        (workspace / ".qiaoma-state.previous.json").write_bytes(progress.read_bytes())
        progress.write_bytes(b"{")
    before = progress.read_bytes()
    with pytest.raises(SystemExit) as error:
        main(["-w", str(workspace), *parts, abbreviation])
    assert error.value.code == 2
    assert "--yes" in capsys.readouterr().err
    assert answer.read_bytes() == b"my_answer = True\n"
    assert progress.read_bytes() == before
    assert not (workspace / "drafts").exists()
    assert not list(workspace.glob("state-damaged-*"))


@pytest.mark.parametrize("parts", [[], ["backup"], ["restore"], ["review"]])
def test_cli_help_is_readable_in_chinese(parts, capsys):
    with pytest.raises(SystemExit) as done:
        main([*parts, "--help"])
    assert done.value.code == 0
    help_text = capsys.readouterr().out
    assert "用法" in help_text and "选项" in help_text and "显示帮助" in help_text
    assert help_text.splitlines()[0].count("用法") == 1
    assert "show this help" not in help_text
    if not parts:
        assert "学习命令" in help_text and "查看版本" in help_text
        assert "{start,tour" not in help_text


@pytest.mark.parametrize(
    "args,detail",
    [
        (["backup"], "--output"),
        (["run"], "题号"),
        (["start", "--path"], "--path"),
        (["plan", "--new", "四"], "整数"),
        (["review", "today"], "due"),
        (["hint", "variables01", "--all", "--level", "1"], "不能同时"),
        (["next", "-w", "学"], "子命令之前"),
        (["next", ""], "空参数"),
    ],
)
def test_cli_errors_explain_how_to_retry(args, detail, capsys):
    with pytest.raises(SystemExit) as error:
        main(args)
    assert error.value.code == 2
    message = capsys.readouterr().err
    assert detail in message and "--help" in message and "用法" in message
    assert "qiaoma qiaoma" not in message


@pytest.mark.parametrize(
    "parts",
    [
        ["doctor"],
        ["start"],
        ["next"],
        ["run", "variables01"],
        ["reset", "variables01", "--yes"],
        ["update-course"],
    ],
)
def test_invalid_explicit_child_never_uses_parent(workspace, monkeypatch, parts):
    monkeypatch.chdir(workspace)
    (workspace / "empty").mkdir()
    target = workspace / "exercises/variables/variables01.py"
    before = target.read_bytes()
    for child in ("", "typo", "empty", "info.toml", "exercises/typo"):
        with pytest.raises(SystemExit) as error:
            main(["-w", child, *parts])
        assert error.value.code == 1
        assert target.read_bytes() == before
        assert not (workspace / "state.json").exists()


def test_copy_next_command_keeps_other_workspace_untouched(
    workspace, monkeypatch, capsys, tmp_path
):
    other = tmp_path / "练习 A [1] & $x"
    main(["init", "--path", str(other)])
    capsys.readouterr()
    monkeypatch.chdir(other)
    chosen = workspace.rename(tmp_path / "练习 B [2] & $y")
    main(["-w", str(chosen), "next"])
    line = capsys.readouterr().out.splitlines()[-1]
    suggestion = line.split("检查：", 1)[1]
    if sys.platform == "win32":
        assert suggestion == f"qiaoma -w '{chosen}' run variables01"
    else:
        assert shlex.split(suggestion) == [
            "qiaoma",
            "-w",
            str(chosen),
            "run",
            "variables01",
        ]
    with pytest.raises(SystemExit) as result:
        main(shlex.split(suggestion)[1:])
    assert result.value.code == 0
    assert State.load(chosen).completed == {"variables01"}
    assert not (other / "state.json").exists()


def test_child_of_course_directory_still_works(workspace, capsys):
    main(["-w", str(workspace / "exercises/variables"), "next"])
    assert "variables01.py" in capsys.readouterr().out


@pytest.mark.parametrize(
    "args, ending",
    [
        (["doctor"], " start"),
        (["hint", "variables01"], " hint variables01 --level 2"),
        (["plan"], " plan --start"),
        (["review", "favorites"], " review favorites --start"),
    ],
)
def test_source_suggestions_retain_launcher_and_explicit_workspace(
    workspace, monkeypatch, capsys, tmp_path, args, ending
):
    state = State.load(workspace)
    state.toggle_favorite("variables01")
    state.save()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "prefix", str(tmp_path / ".qiaoma-run/key"))
    main(["-w", "workspace", *args])
    result = capsys.readouterr().out
    assert "start.py -w workspace" + ending in result
    assert "qiaoma " + ending.lstrip() not in result
    assert str(tmp_path) not in result


def test_windows_portable_command_quotes_powershell_paths(monkeypatch, tmp_path):
    app = tmp_path / "Qiaoma Test"
    app.mkdir()
    (app / "Qiaoma.exe").touch()
    monkeypatch.setattr(
        commands,
        "sys",
        SimpleNamespace(platform="win32", executable=str(app / "runtime/python.exe")),
    )
    monkeypatch.chdir(app)
    line = commands.command("next", workspace="我的 $课 '一' & B")
    assert line == r".\Qiaoma.exe -w '我的 $课 ''一'' & B' next"
    monkeypatch.chdir(tmp_path)
    assert commands.command("doctor") == f"& '{app / 'Qiaoma.exe'}' doctor"


def test_module_command_keeps_python(monkeypatch):
    monkeypatch.setattr(sys, "orig_argv", ["python", "-m", "qiaoma", "next"])
    assert commands.command("next") == "python -m qiaoma next"


def test_redirected_plan_keeps_width_without_opening_a_console(
    workspace, capsys, monkeypatch
):
    from rich.cells import cell_len

    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.setenv("COLUMNS", "40")
    monkeypatch.setattr("qiaoma.cli.get_console", lambda: pytest.fail("无需打开控制台"))
    main(["-w", str(workspace), "plan"])
    text = capsys.readouterr().out
    body, command_line = text.rstrip().rsplit("\n", 1)
    assert "今日学习计划" in body and "variables01" in body
    assert all(cell_len(line) <= 40 for line in body.splitlines())
    assert "plan --start" in command_line and "\x1b" not in text


def test_due_after_rechecking_saved_answer(workspace, capsys):
    state = State.load(workspace)
    state.record_result("variables01", "passed", today=date.today() - timedelta(days=2))
    state.save()
    with pytest.raises(SystemExit) as result:
        main(["-w", str(workspace), "run", "variables01"])
    assert result.value.code == 0
    output = capsys.readouterr().out
    assert "已逾期" in output and "下次复习" not in output
    assert "-w " in output and " review due --start" in output


@pytest.mark.parametrize(
    ("signal", "code", "notice"),
    [(KeyboardInterrupt, 130, "已中断"), (EOFError, 1, "未收到确认")],
)
def test_reset_cancel_keeps_work(workspace, monkeypatch, capsys, signal, code, notice):
    answer = workspace / "exercises/variables/variables01.py"
    progress = workspace / "state.json"
    answer.write_bytes("变量 = '练习'\r\n".encode())
    progress.write_bytes(b'{"completed":["variables01"]}')
    before = (answer.read_bytes(), progress.read_bytes())

    def cancel(_prompt):
        raise signal

    monkeypatch.setattr("builtins.input", cancel)
    with pytest.raises((SystemExit, KeyboardInterrupt)) as error:
        main(["-w", str(workspace), "reset", "variables01"])
    assert isinstance(error.value, SystemExit)
    assert error.value.code == code
    assert notice in capsys.readouterr().out
    assert (answer.read_bytes(), progress.read_bytes()) == before
    assert not (workspace / "drafts").exists()


def test_cli_reset_does_not_replace_edits_made_during_confirmation(
    workspace, monkeypatch
):
    path = load_manifest(workspace).exercise("variables01").path(workspace)

    def concurrent_edit(prompt):
        path.write_bytes(b"# new answer")
        return "y"

    monkeypatch.setattr("builtins.input", concurrent_edit)
    with pytest.raises(SystemExit) as result:
        main(["-w", str(workspace), "reset", "variables01"])
    assert result.value.code == 1
    assert path.read_bytes() == b"# new answer"


def test_cli_reset_keeps_file_created_during_confirmation(workspace, monkeypatch):
    path = load_manifest(workspace).exercise("variables01").path(workspace)
    path.rename(workspace / "previous")

    def save_as(prompt):
        path.write_bytes(b"# editor just saved")
        return "yes"

    monkeypatch.setattr("builtins.input", save_as)
    with pytest.raises(SystemExit) as result:
        main(["-w", str(workspace), "reset", "variables01"])
    assert result.value.code == 1
    assert path.read_bytes() == b"# editor just saved"


def test_cli_reset_mentions_saved_draft(workspace, capsys):
    path = load_manifest(workspace).exercise("variables01").path(workspace)
    before = path.read_bytes()
    main(["-w", str(workspace), "reset", "variables01", "--yes"])
    assert "drafts" in capsys.readouterr().out
    (saved,) = (workspace / "drafts").iterdir()
    assert saved.read_bytes() == before


@pytest.mark.parametrize(
    "command",
    [
        ["next"],
        ["-w", ".", "favorite", "variables01"],
        ["start", "--path", "."],
        ["init", "--path", "新目录"],
    ],
)
def test_bundled_course_cannot_be_selected_as_a_student_workspace(
    workspace, monkeypatch, command, capsys
):
    from qiaoma.core import workspace as paths

    monkeypatch.setattr(paths, "packaged_curriculum", lambda: workspace)
    monkeypatch.chdir(workspace)
    before = {p: p.read_bytes() for p in workspace.rglob("*") if p.is_file()}
    with pytest.raises(SystemExit) as error:
        main(command)
    assert error.value.code == 1 and "内置课程" in capsys.readouterr().out
    assert {p: p.read_bytes() for p in workspace.rglob("*") if p.is_file()} == before


def test_redirected_start_reports_broken_state_instead_of_claiming_ready(
    workspace, monkeypatch, capsys
):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    path = workspace / "state.json"
    path.write_bytes(b"{")
    with pytest.raises(SystemExit) as error:
        main(["start", "--path", str(workspace)])
    output = capsys.readouterr().out
    assert error.value.code == 1 and "已就绪" not in output
    assert "recover" in output and "doctor" in output
    assert path.read_bytes() == b"{"
