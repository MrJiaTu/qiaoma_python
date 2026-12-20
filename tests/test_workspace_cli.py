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
