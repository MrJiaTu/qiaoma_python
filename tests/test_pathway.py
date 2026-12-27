"""自由续学、个性化路径和到期复习应读同一份学习记录。"""

from datetime import date, timedelta

import pytest
from textual.widgets import OptionList

from qiaoma.app import QiaomaApp
from qiaoma.cli import main
from qiaoma.core import runner
from qiaoma.core.manifest import Exercise, Topic, load_manifest
from qiaoma.core.pathway import format_route
from qiaoma.core.plan import format_plan, next_item
from qiaoma.core.review import check_review, review_starter
from qiaoma.core.state import State

TODAY = date(2026, 12, 31)
DAY = timedelta(days=1)


def test_resume_after_pass_matches_auto_advance_and_fills_gaps(workspace):
    state = State.load(workspace)
    course = load_manifest(workspace)
    first, _, current = course.exercises
    second = Exercise("strings02", "strings", "短字符串")
    third = Exercise("strings03", "strings", "长字符串")
    course.exercises.extend([second, third])
    state.set_current(current.id)
    state.mark_done(current.id)
    assert state.resume_exercise(course) == second
    state.mark_done(second.id)
    assert (
        state.resume_exercise(course)
        == state.next_pending_after(current, course)
        == third
    )
    state.set_current(third.id)
    state.mark_done(third.id)
    assert state.resume_exercise(course) == first
    state.completed.remove(second.id)
    assert state.resume_exercise(course) == second


def test_plan_prefers_current_track_and_does_not_reveal_locked_titles(workspace):
    state = State.load(workspace)
    course = load_manifest(workspace)
    course.topics.extend(
        [Topic("mid1", "课题 A", "中级"), Topic("mid2", "课题 B", "中级")]
    )
    current = Exercise("mid101", "mid1", "中级起点")
    target = Exercise("mid201", "mid2", "中级下一步")
    course.exercises.extend([current, target])
    state.set_current(current.id)
    state.record_result(current.id, "passed")
    assert next_item(state, course) == ("new", target)
    route = format_route(state, course).plain
    assert "中级下一步" in route and "年龄计算" not in route
    assert "初级  0/3" in route and "中级  1/2" in route


def test_next_review_uses_local_dates_omits_stale_records_and_groups_ties(workspace):
    state = State.load(workspace)
    course = load_manifest(workspace)
    assert state.upcoming_review(course, today=TODAY) is None
    state.record_result("removed", "passed", today=TODAY)
    state.mark_done("strings01")
    assert state.upcoming_review(course, today=TODAY) is None
    for key in ("variables01", "variables02"):
        state.record_result(key, "passed", today=TODAY)
    assert state.upcoming_review(course, today=TODAY) == (TODAY + DAY, 2)
    assert "今天待复习 1 题" in format_route(state, course, today=TODAY).plain
    state.record_result("strings01", "passed", today=TODAY, review=True)
    assert "下次复习 2027-01-01 · 3 题" in format_plan(state, course, today=TODAY).plain
    assert state.upcoming_review(course, today=TODAY + DAY) is None
    assert len(state.due_exercises(course, today=TODAY + DAY)) == 3


def test_cli_route_and_empty_review_never_write(workspace, capsys):
    main(["-w", str(workspace), "route"])
    output = capsys.readouterr().out
    assert "学习路径" in output and "饭卡找零" in output and "年龄计算" not in output
    assert not (workspace / "state.json").exists()
    state = State.load(workspace)
    state.record_result("variables01", "passed")
    state.save()
    original = (workspace / "state.json").read_bytes()
    main(["-w", str(workspace), "review", "due"])
    main(["-w", str(workspace), "route"])
    out = capsys.readouterr().out
    assert out.count(f"下次复习 {date.today() + DAY} · 1 题") == 2
    assert "年龄计算" in out
    assert (workspace / "state.json").read_bytes() == original


def test_custom_due_review_never_loads_or_changes_answer(workspace):
    ex = load_manifest(workspace).exercise("variables01")
    previous = ex.path(workspace).read_bytes()
    starter = review_starter(ex)
    assert "空白副本" in starter and "change" not in starter
    assert check_review(workspace, ex, starter).status == "blocked"
    assert check_review(workspace, ex, "change = 65").passed
    assert ex.path(workspace).read_bytes() == previous


def test_external_edit_during_cli_check_discards_stale_result(
    workspace, monkeypatch, capsys
):
    def race(root, ex):
        ex.path(root).write_bytes(b"change = 72")
        return runner.CheckResult("passed", "ignored")

    monkeypatch.setattr(runner, "run_check", race)
    with pytest.raises(SystemExit) as error:
        main(["-w", str(workspace), "run", "variables01"])
    assert error.value.code == 1
    assert "未计入学习记录" in capsys.readouterr().out
    assert not (workspace / "state.json").exists()
    assert (
        load_manifest(workspace).exercise("variables01").path(workspace).read_bytes()
        == b"change = 72"
    )


async def test_plan_keys_resume_and_open_due_review(workspace):
    state = State.load(workspace)
    state.record_result("variables01", "passed", today=date.today() - DAY)
    state.set_current("strings01")
    state.save()
    app = QiaomaApp(workspace, show_plan=True)
    async with app.run_test(size=(80, 26)) as pilot:
        await pilot.pause()
        await pilot.press("f7")
        assert app.screen._is_copy and "change" not in app.screen.editor.text
        await pilot.press("ctrl+g", "f8")
        assert app.screen.exercise_id == "strings01"
        assert not app.screen._is_copy


async def test_due_queue_explains_upcoming_date(workspace):
    state = State.load(workspace)
    state.record_result("variables01", "passed")
    state.save()
    app = QiaomaApp(workspace)
    async with app.run_test(size=(40, 16)) as pilot:
        await pilot.press("f7", "d")
        row = app.screen.query_one(OptionList).get_option_at_index(0)
        assert row.disabled and f"{date.today() + DAY}" in str(row.prompt)
        await pilot.press("enter")
        assert app.screen.source == "due"
