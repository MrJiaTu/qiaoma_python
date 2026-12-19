"""命令行学习记录、复习、分级提示。"""

from __future__ import annotations

import pytest

from qiaoma.cli import main
from qiaoma.core.manifest import load_manifest
from qiaoma.core.state import State


@pytest.fixture
def cli(workspace, capsys):
    def invoke(*args, code=0):
        try:
            main(["-w", str(workspace), *args])
        except SystemExit as exit:
            assert exit.code == code
        else:
            assert code == 0
        return capsys.readouterr().out

    return invoke


def test_attempt_mistake_and_recovery(cli, workspace):
    manifest = load_manifest(workspace)
    exercise = manifest.exercise("variables01")
    exercise.path(workspace).write_text("change = 1 / 0", encoding="utf-8")
    assert "ZeroDivisionError" in cli("run", exercise.id, code=1)
    assert "饭卡找零" in cli("review")
    assert State.load(workspace).stats(manifest).attempts == 1

    exercise.path(workspace).write_text("change = 65", encoding="utf-8")
    cli("run", exercise.id)
    assert "饭卡找零" not in cli("review")
    assert "我还没做完" in cli("run", "variables02", code=1)
    stats = State.load(workspace).stats(manifest)
    assert (stats.attempts, stats.passes, stats.completed) == (2, 1, 1)
    assert "首题通过" in cli("stats")


def test_missing_file_does_not_create_mistake(cli, workspace):
    manifest = load_manifest(workspace)
    manifest.exercise("variables01").path(workspace).unlink()
    cli("run", "variables01", code=1)
    state = State.load(workspace)
    assert not state.mistakes
    assert state.stats(manifest).attempts == 0


def test_favorite_and_review_respect_lock(cli, workspace):
    assert "未解锁" in cli("favorite", "variables02", code=1)
    cli("favorite", "variables01")
    cli("run", "variables01")
    assert "饭卡找零" in cli("review", "favorites")
    cli("favorite", "variables01")
    assert "饭卡找零" not in cli("review", "favorites")
    assert not State.load(workspace).favorites


def test_hint_levels_and_lock(cli):
    first = cli("hint", "variables01")
    assert "先算出总价" in first and "再用减法求找零" not in first
    assert "再用减法求找零" in cli("hint", "variables01", "--level", "2")
    assert "再用减法求找零" in cli("hint", "variables01", "--all")
    assert "未解锁" in cli("hint", "variables02", "--all", code=1)
    assert "提示" in cli("hint", "variables01", "--level", "3", code=1)
