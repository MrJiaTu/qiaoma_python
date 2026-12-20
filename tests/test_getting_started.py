"""首次启动、升级前的进度和热身到第一题的真实按键流程。"""

import json
import sys
from pathlib import Path

import pytest

from qiaoma.app import QiaomaApp
from qiaoma.cli import main
from qiaoma.core.state import State
from qiaoma.core.workspace import start_workspace
from qiaoma.screens.exercise import ExerciseScreen
from qiaoma.screens.plan import PlanModal
from qiaoma.screens.welcome import WelcomeModal


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    return tmp_path / ".qiaoma"


def test_auto_setup_then_return_to_same_workspace(home, monkeypatch, capsys):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    main([])
    assert "已就绪" in capsys.readouterr().out
    exercise = home / "exercises/variables/variables01.py"
    exercise.write_bytes(b"# private")
    assert not (home / "state.json").exists()
    main(["start"])
    assert exercise.read_bytes() == b"# private"
    assert start_workspace() == home
    custom = home.parent / "第一课 [test] 学习"
    main(["start", "--path", str(custom)])
    assert (custom / "checks/variables/variables01.py").exists()
    monkeypatch.chdir(custom / "exercises/variables")
    assert start_workspace() == custom


def test_tour_is_optional_and_existing_progress_skips_it(home, monkeypatch):
    launches = []
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(
        QiaomaApp, "run", lambda self: launches.append(self._show_welcome)
    )
    main(["start"])
    state = home / "state.json"
    state.write_text('{"completed":["variables01"]}', encoding="utf-8")
    previous = state.read_bytes()
    main([])
    main(["tour"])
    assert launches == [True, False, True]
    assert state.read_bytes() == previous


def test_unrecognized_directory_never_overwrites_or_falls_back(home, capsys):
    home.mkdir()
    keep = home / "state.json"
    keep.write_bytes(b"{}")
    with pytest.raises(ValueError, match="已有内容"):
        start_workspace()
    assert list(home.iterdir()) == [keep]
    custom = start_workspace(home.parent / "other")
    with pytest.raises(SystemExit):
        main(["-w", str(custom.parent / "missing"), "doctor"])
    assert "info.toml" in capsys.readouterr().out


def test_explicit_typo_never_resets_home(home):
    start_workspace()
    first = home / "exercises/variables/variables01.py"
    first.write_bytes(b"# saved answer")
    with pytest.raises(SystemExit):
        main(["-w", "typo", "reset", "variables01", "--yes"])
    assert first.read_bytes() == b"# saved answer"


@pytest.mark.parametrize(
    "bad", ["{", "null", '{"progress":1}', '{"activity":{"oops":{}}}']
)
def test_bad_progress_is_left_intact(home, capsys, bad):
    start_workspace()
    path = home / "state.json"
    path.write_bytes(bad.encode())
    with pytest.raises(SystemExit):
        main(["next"])
    assert "qiaoma doctor" in capsys.readouterr().out
    assert path.read_bytes() == bad.encode()


async def test_try_then_start_and_check_with_f12(home):
    course = start_workspace()
    app = QiaomaApp(course, show_welcome=True, show_plan=True)
    exercise = app.manifest.exercise("variables01")
    starter = exercise.path(course).read_text(encoding="utf-8")
    async with app.run_test(size=(80, 24)) as pilot:
        await pilot.pause()
        assert isinstance(app.screen, WelcomeModal)
        await pilot.press("enter", "ctrl+s", "*", "f12", "enter")
        screen = app.screen
        assert isinstance(screen, ExerciseScreen)
        assert screen.editor.text == starter
        assert app.state.stats(app.manifest).attempts == 0
        assert State.load(course).welcome_seen
        screen.editor.load_text(
            "card_money=50\nnoodle_price=12.5\nbalance=card_money-noodle_price"
        )
        await pilot.pause()
        await pilot.press("f12")
        for _ in range(80):
            if screen.result_panel.has_class("passed"):
                break
            await pilot.pause(0.05)
        assert "通过 4/4 项" in str(screen.result_panel.render())
        assert app.state.stats(app.manifest).attempts == 1
    assert State.load(course).is_done("variables01")


async def test_skip_tour_goes_to_plan_without_executing_anything(home):
    app = QiaomaApp(start_workspace(), show_welcome=True, show_plan=True)
    async with app.run_test() as pilot:
        await pilot.pause()
        await pilot.press("escape")
        assert isinstance(app.screen, PlanModal)
    data = json.loads((home / "state.json").read_text(encoding="utf-8"))
    assert data["welcome_seen"] and not data["completed"] and not data["activity"]
    assert data["current"] is None


def test_non_utf8_redirected_cli_can_print_chinese():
    import os
    import subprocess

    result = subprocess.run(
        [sys.executable, "-m", "qiaoma", "guide", "variables"],
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
        capture_output=True,
        timeout=30,
        check=True,
    )
    assert "易错点" in result.stdout.decode("utf-8")
