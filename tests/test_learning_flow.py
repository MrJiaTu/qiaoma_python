"""用真实课程验证计划、复习、手册和判题之间的数据流。"""

from datetime import date, timedelta

import pytest

from qiaoma.app import QiaomaApp
from qiaoma.cli import main
from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.plan import set_goals
from qiaoma.core.state import State
from qiaoma.core.workspace import init_workspace
from qiaoma.screens.handbook import HandbookModal
from qiaoma.screens.plan import PlanModal


@pytest.fixture
def course(tmp_path):
    return init_workspace(tmp_path / "student")


def prepare_review(course):
    exercise = load_manifest(course).exercise("variables01")
    path = exercise.path(course)
    path.write_text(reference_code(exercise) + "\n# saved answer", encoding="utf-8")
    state = State.load(course)
    state.record_result(exercise.id, "passed", today=date.today() - timedelta(days=1))
    state.set_current("strings01")
    set_goals(state, new=1, review=1, challenge=0)
    return path


async def submit(pilot, screen, text, status):
    screen.editor.load_text(text)
    await pilot.pause()
    await pilot.press("ctrl+s")
    for _ in range(80):
        if screen.result_panel.has_class(status):
            return str(screen.result_panel.render())
        await pilot.pause(0.05)
    pytest.fail(str(screen.result_panel.render()))


async def test_daily_plan_review_then_new_question(course):
    path = prepare_review(course)
    original = path.read_bytes()
    app = QiaomaApp(course, show_plan=True)
    async with app.run_test(size=(92, 29)) as pilot:
        await pilot.pause()
        assert isinstance(app.screen, PlanModal)
        await pilot.press("enter")
        screen = app.screen
        assert screen.exercise_id == "variables01" and "独立副本" in str(
            screen.editor.border_subtitle
        )
        assert (
            "我还没做完" in screen.editor.text
            and "saved answer" not in screen.editor.text
        )
        await pilot.press("f10")
        assert isinstance(app.screen, HandbookModal)
        await pilot.press("escape")
        assert not any(app.state.help_counts(screen.exercise_id))
        message = await submit(
            pilot,
            screen,
            reference_code(app.manifest.exercise("variables01")),
            "passed",
        )
        assert "通过 4/4 项" in message and "已掌握" in message
        assert app.state.due_date("variables01") == date.today() + timedelta(days=3)
        assert app.state.current_id == "strings01"
        await pilot.press("f9", "f9")
        assert screen.exercise_id == "strings01" and "独立副本" not in str(
            screen.editor.border_subtitle
        )
        message = await submit(
            pilot, screen, reference_code(app.manifest.exercise("strings01")), "passed"
        )
        assert "今日计划已完成" in message
        assert screen._next_id is None
        assert State.load(course).daily_counts() == {
            "review": 1,
            "new": 1,
            "challenge": 0,
        }
        await pilot.press("ctrl+g")
        assert isinstance(app.screen, PlanModal)
    assert path.read_bytes() == original


async def test_due_review_reset_failure_and_exit_preserve_original(course):
    path = prepare_review(course)
    original = path.read_bytes()
    app = QiaomaApp(course, review_source="due")
    async with app.run_test() as pilot:
        screen = app.screen
        initial = screen.editor.text
        await pilot.press("ctrl+s")
        await pilot.pause()
        assert app.state.stats(app.manifest).attempts == 1
        message = await submit(
            pilot, screen, "card_money=50\nnoodle_price=12.5\nbalance=37.5", "failed"
        )
        assert "不同余额" in message and "通过 1/4 项" in message
        assert path.read_bytes() == original
        await pilot.press("f2")
        assert screen.editor.text == initial
        await pilot.press("x", "ctrl+q")
    assert path.read_bytes() == original
    state = State.load(course)
    assert state.current_id == "strings01"
    assert state.mastery("variables01") == "待订正"
    assert state.is_done("variables01")
    assert state.daily_counts()["review"] == 0


async def test_review_with_help_is_scheduled_for_tomorrow(course):
    path = prepare_review(course)
    original = path.read_bytes()
    app = QiaomaApp(course)
    async with app.run_test() as pilot:
        screen = app.screen
        await pilot.press("f7", "d", "enter", "f1", "ctrl+r", "escape")
        message = await submit(
            pilot,
            screen,
            reference_code(app.manifest.exercise("variables01")),
            "passed",
        )
        assert "本轮复习完成" in message
        await pilot.press("f8")
        assert screen.exercise_id == "strings01"
    assert path.read_bytes() == original
    state = State.load(course)
    assert state.mastery("variables01") == "已完成"
    assert state.due_date("variables01") == date.today() + timedelta(days=1)
    assert state.help_counts("variables01") == (1, 0, 1)


def test_guide_plan_and_checks_cli(course, capsys):
    args = ["-w", str(course)]
    main(["guide", "variables"])
    assert "易错点" in capsys.readouterr().out
    main([*args, "plan", "--new", "1", "--review", "0", "--challenge", "0"])
    assert "variables01" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main([*args, "plan", "--new", "7", "--review", "-1"])
    assert State.load(course).daily_goals["new"] == 1
    ex = load_manifest(course).exercise("variables01")
    ex.path(course).write_text(reference_code(ex), encoding="utf-8")
    main([*args, "hint", ex.id])
    with pytest.raises(SystemExit) as code:
        main([*args, "run", ex.id])
    assert code.value.code == 0
    text = capsys.readouterr().out
    assert "通过 4/4 项" in text and "刚好用完" in text and "下次复习" in text
    assert State.load(course).mastery(ex.id) == "已完成"
    main([*args, "plan", "--start"])
    assert "今日计划已完成" in capsys.readouterr().out
    main([*args, "review", "due"])
    assert "没有到期" in capsys.readouterr().out


async def test_graduate_starts_review_without_revealing_answers(course):
    path = prepare_review(course)
    original = path.read_bytes()
    state = State.load(course)
    for exercise in load_manifest(course).exercises:
        state.mark_done(exercise.id)
    state.save()
    app = QiaomaApp(course, show_plan=True)
    async with app.run_test() as pilot:
        await pilot.pause()
        assert isinstance(app.screen, PlanModal)
        assert "saved answer" not in app.screen_stack[-2].editor.text
        await pilot.press("enter")
        assert app.screen.exercise_id == "variables01"
        assert "独立副本" in str(app.screen.editor.border_subtitle)
    assert path.read_bytes() == original
