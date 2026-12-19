"""三级提示、解锁和实战练习。"""

import pytest

from qiaoma.app import QiaomaApp
from qiaoma.cli import main
from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import run_check
from qiaoma.core.state import State
from qiaoma.core.workspace import init_workspace
from qiaoma.screens.reference import ReferenceModal
from qiaoma.widgets.editor import PythonEditor


@pytest.fixture
def course(tmp_path):
    return init_workspace(tmp_path / "my-course")


def test_hint_cli_keeps_solution_separate_and_obeys_locks(course, capsys):
    args = ["-w", str(course), "hint"]
    ex = load_manifest(course).exercise("variables01")
    answer = reference_code(ex).splitlines()[-1]
    main([*args, ex.id, "--all"])
    out = capsys.readouterr().out
    assert all(hint in out for hint in ex.hints)
    assert answer not in out
    main([*args, ex.id, "--level", "3"])
    assert answer in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main([*args, "variables02", "--level", "3"])
    out = capsys.readouterr().out
    assert "未解锁" in out and "birth_year" not in out
    state = State.load(course)
    assert state.help_counts(ex.id) == (1, 1, 1)
    assert state.help_counts("variables02") == (0, 0, 0)
    assert state.stats(load_manifest(course)).attempts == 0
    assert not (course / "solutions").exists()


def test_cli_difficulty_and_targeted_review(course, capsys):
    args = ["-w", str(course)]
    main([*args, "list", "--difficulty", "基础"])
    out = capsys.readouterr().out
    assert "practice01" in out and "practice02" not in out
    assert "ledger01" not in out
    main([*args, "review", "targeted"])
    assert "暂时没有" in capsys.readouterr().out
    state = State.load(course)
    state.record_result("practice01", "failed")
    state.record_result("practice01", "failed")
    state.save()
    main([*args, "review", "targeted"])
    out = capsys.readouterr().out
    assert "practice01" in out and "错 2 次" in out
    assert "practice02" not in out


async def test_reference_is_read_only_and_preserves_editor_and_history(course):
    app = QiaomaApp(course)
    async with app.run_test(size=(80, 26)) as pilot:
        screen = app.screen
        screen.load_exercise("practice01")
        await pilot.pause()
        before = screen.editor.text
        reference = reference_code(app.manifest.exercise("practice01"))
        assert "基础" in str(screen.editor.border_subtitle)
        for _ in range(2):
            await pilot.press("f1")
            assert screen.hint_panel.display
            assert reference not in str(screen.hint_panel.render())
        assert "Ctrl+R" in str(screen.hint_panel.border_subtitle)
        await pilot.press("f1")
        assert not screen.hint_panel.display
        await pilot.press("ctrl+r")
        assert isinstance(app.screen, ReferenceModal)
        code = app.screen.query_one(PythonEditor)
        assert code.read_only and code.text == reference
        await pilot.press("x", "end", "escape")
        assert screen is app.screen and screen.editor.text == before
        assert app.state.stats(app.manifest).attempts == 0
        assert app.state.help_counts("practice01") == (1, 1, 1)
        assert not app.state.completed
        assert (
            app.manifest.exercise("practice01").path(course).read_text(encoding="utf-8")
            == before
        )


def test_practice_and_projects_require_implementation(course):
    manifest = load_manifest(course)
    state = State.load(course)
    for topic in ("practice", "ledger", "grades", "organizer"):
        exercises = manifest.exercises_for(topic)
        assert state.is_unlocked(manifest, exercises[0])
        for ex in exercises:
            path = ex.path(course)
            text = path.read_text(encoding="utf-8")
            assert run_check(course, ex).status == "blocked"
            path.write_text(text.replace("# 我还没做完\n", ""), encoding="utf-8")
            result = run_check(course, ex)
            assert result.status == "failed" and not result.internal_error, ex.id
