"""CLI 层的顺序解锁拦截：不留 hint/run/reset 后门。"""
from __future__ import annotations

from pathlib import Path

import pytest

from qiaoma.cli import main
from qiaoma.core.manifest import load_manifest
from qiaoma.core.state import State

# conftest 迷你工作区里 variables02 的提示文本，用于断言未泄露
VARIABLES02_HINT = "用当前年份减去出生年份"


def argv(*parts: str) -> list:
    return list(parts)


def test_hint_refuses_locked_exercise(workspace: Path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(argv("-w", str(workspace), "hint", "variables02"))
    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert "未解锁" in out
    assert VARIABLES02_HINT not in out


def test_run_refuses_locked_exercise(workspace: Path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(argv("-w", str(workspace), "run", "variables02"))
    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert "未解锁" in out
    # 判题根本没跑：被拦时不会输出题目代码的任何运行信息
    assert "我还没做完" not in out


def test_reset_refuses_locked_exercise(workspace: Path, capsys):
    manifest = load_manifest(workspace)
    exercise = manifest.exercise("variables02")
    edited = "# 我改了一半\n"
    exercise.path(workspace).write_text(edited, encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        main(argv("-w", str(workspace), "reset", "variables02", "--yes"))
    assert exc.value.code == 1
    assert exercise.path(workspace).read_text(encoding="utf-8") == edited
    assert "未解锁" in capsys.readouterr().out


def test_hint_allows_first_exercise_of_topic(workspace: Path, capsys):
    main(argv("-w", str(workspace), "hint", "variables01"))  # 不应抛 SystemExit
    out = capsys.readouterr().out
    assert "先算出总价" in out


def test_hint_allows_after_predecessor_done(workspace: Path, capsys):
    state = State.load(workspace)
    state.mark_done("variables01")
    state.save()

    main(argv("-w", str(workspace), "hint", "variables02"))
    assert VARIABLES02_HINT in capsys.readouterr().out


def test_run_saves_progress_and_unlocks_next(workspace: Path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["-w", str(workspace), "run", "variables01"])
    assert exc.value.code == 0
    assert State.load(workspace).completed == {"variables01"}
    main(["-w", str(workspace), "hint", "variables02"])
    assert VARIABLES02_HINT in capsys.readouterr().out


@pytest.mark.parametrize("exercise", ["variables02", "strings01"])
def test_unsuccessful_run_preserves_progress(workspace: Path, exercise):
    state = State.load(workspace)
    state.mark_done("variables01")
    state.set_current("variables02")
    state.save()
    with pytest.raises(SystemExit) as exc:
        main(["-w", str(workspace), "run", exercise])
    assert exc.value.code == 1
    saved = State.load(workspace)
    assert saved.completed == {"variables01"}
    assert saved.current_id == "variables02"


@pytest.mark.parametrize("current, expected", [
    (None, "variables01"),
    ("strings01", "strings01"),
    ("variables02", "variables01"),
    ("missing", "variables01"),
])
def test_next_resumes_only_accessible_exercises(workspace: Path, capsys, current, expected):
    state = State.load(workspace)
    state.current_id = current
    state.save()
    main(["-w", str(workspace), "next"])
    out = capsys.readouterr().out
    assert f"{expected}.py" in out
    assert "qiaoma -w " in out and str(workspace) in out
    assert f" run {expected}" in out
    assert "年龄计算" not in out
    assert State.load(workspace).current_id == current


def test_next_after_graduation(workspace: Path, capsys):
    state = State.load(workspace)
    for exercise in load_manifest(workspace).exercises:
        state.mark_done(exercise.id)
    state.save()
    main(["-w", str(workspace), "next"])
    assert "恭喜毕业" in capsys.readouterr().out
