"""每日计划选题、保存和快捷键。"""

from datetime import date, timedelta

import pytest
from rich.cells import cell_len
from textual.containers import VerticalScroll
from textual.widgets import Static

from qiaoma.app import QiaomaApp
from qiaoma.core.manifest import Exercise, Topic, load_manifest
from qiaoma.core.plan import format_plan, next_item, set_goals
from qiaoma.core.state import State
from qiaoma.screens.plan import PlanModal


async def test_plan_shows_content_before_first_resize(workspace):
    """初始一帧已有计划与操作说明，无需等待 resize 后的下一次刷新。"""
    observed = []

    class OpeningPlan(PlanModal):
        def on_mount(self):
            observed.extend(
                str(self.query_one(key, Static).render())
                for key in ("#plan-summary", "#plan-keys")
            )

    app = QiaomaApp(workspace)
    async with app.run_test(size=(80, 24)) as pilot:
        await app.push_screen(OpeningPlan(app))
        await pilot.pause()
        assert "今日学习计划" in observed[0]
        assert "F8" in observed[1] and "Enter" in observed[1]


async def test_plan_relative_change_uses_the_value_at_lock_time(workspace, monkeypatch):
    from contextlib import contextmanager

    from qiaoma.core import state

    lock = state.workspace_lock
    app = QiaomaApp(workspace, show_plan=True)

    @contextmanager
    def other_window_first(root):
        with monkeypatch.context() as patch:
            patch.setattr(state, "workspace_lock", lock)
            set_goals(State.load(root), review=8, challenge=9)
        with lock(root):
            yield

    async with app.run_test(size=(32, 16)) as pilot:
        await pilot.pause()
        monkeypatch.setattr(state, "workspace_lock", other_window_first)
        await pilot.press("right")
        assert State.load(workspace).daily_goals == {
            "new": 4,
            "review": 9,
            "challenge": 9,
        }


def test_set_goals_validates_all_before_saving(workspace):
    state = State.load(workspace)
    state.mark_done("variables01")
    state.set_current("strings01")
    set_goals(state, review=0, challenge=99)
    saved = State.load(workspace)
    assert saved.current_id == "strings01" and saved.is_done("variables01")
    assert saved.daily_goals == {"new": 4, "review": 0, "challenge": 99}
    for invalid in (-1, 100, True, 1.5, "3"):
        with pytest.raises(ValueError, match="挑战"):
            set_goals(state, new=8, challenge=invalid)
        assert state.daily_goals == saved.daily_goals
        assert State.load(workspace).daily_goals == saved.daily_goals


def test_new_items_continue_current_topic_and_respect_locks(workspace):
    state = State.load(workspace)
    course = load_manifest(workspace)
    first, second, third = course.exercises
    extra = Exercise("strings02", "strings", difficulty="进阶")
    course.exercises.append(extra)
    state.set_current(second.id)
    assert next_item(state, course) == ("new", first)
    state.set_current(third.id)
    assert next_item(state, course) == ("new", third)
    state.record_result(third.id, "passed")
    assert next_item(state, course) == ("new", extra)
    state.set_current("removed")
    assert next_item(state, course) == ("new", first)
    assert "还差 3 题" in format_plan(state, course).plain


def test_recompute_after_each_pass_and_across_days(workspace):
    state = State.load(workspace)
    course = load_manifest(workspace)
    first, second, third = course.exercises
    challenge = Exercise("variables03", "variables", "综合题", difficulty="挑战")
    course.exercises.append(challenge)
    today = date(2026, 1, 1)
    yesterday = today - timedelta(days=1)
    set_goals(state, new=1, review=1, challenge=1)
    state.record_result(first.id, "passed", today=yesterday)
    assert next_item(state, course, today=yesterday) is None
    summary = format_plan(state, course, today=yesterday).plain
    assert "先做前置题" in summary and "暂无到期" in summary and "综合题" not in summary

    assert next_item(state, course, today=today) == ("review", first)
    state.record_result(first.id, "passed", today=today, review=True)
    assert next_item(state, course, today=today) == ("new", second)
    state.record_result(second.id, "passed", today=today)
    assert next_item(state, course, today=today) == ("challenge", challenge)
    state.record_result(challenge.id, "passed", difficulty="挑战", today=today)
    assert next_item(state, course, today=today) is None
    summary = format_plan(state, course, today=today).plain
    assert "3/3 题" in summary and "今日计划已完成" in summary
    assert not state.is_done(third.id)


def test_challenge_stays_in_current_track_or_started_topics(workspace):
    state = State.load(workspace)
    course = load_manifest(workspace)
    course.topics.append(Topic("advanced", "面试题", track="面试"))
    hard = Exercise("advanced01", "advanced", "缓存", difficulty="挑战")
    harder = Exercise("advanced02", "advanced", "调度", difficulty="挑战")
    course.exercises.extend([hard, harder])
    set_goals(state, new=0, review=0, challenge=2)
    assert next_item(state, course) is None
    summary = format_plan(state, course).plain
    assert "可切换轨道" in summary and "缓存" not in summary
    state.set_current(hard.id)
    assert next_item(state, course) == ("challenge", hard)
    state.record_result(hard.id, "passed", difficulty="挑战")
    state.set_current("variables01")
    assert next_item(state, course) == ("challenge", harder)
    course.topics.append(Topic("basic", "基础练习", track="初级"))
    basic = Exercise("basic01", "basic", difficulty="挑战")
    course.exercises.insert(0, basic)
    assert next_item(state, course) == ("challenge", basic)


def test_disabled_exhausted_and_over_target_are_distinct(workspace):
    state = State.load(workspace)
    course = load_manifest(workspace)
    set_goals(state, review=0, new=1, challenge=1)
    for exercise in course.exercises:
        state.record_result(exercise.id, "passed")
    summary = format_plan(state, course, width=32).plain
    assert all(cell_len(line) <= 32 for line in summary.splitlines())
    assert "1/2 题" in summary and "暂无挑战" in summary and "已关闭" in summary
    assert "今日计划已完成" not in summary
    set_goals(state, new=5)
    assert "暂无新题" in format_plan(state, course).plain
    set_goals(state, new=0, challenge=0)
    assert "所有目标已关闭" in format_plan(state, course).plain
    assert next_item(state, course) is None


async def test_adjust_plan_refreshes_persistent_state_and_fits_small_screen(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test(size=(80, 26)) as pilot:
        outcomes = []
        screen = PlanModal(app)
        app.push_screen(screen, outcomes.append)
        await pilot.pause()
        panel = screen.query_one(VerticalScroll)
        assert panel.max_scroll_y == 0
        external = State.load(workspace)
        external.toggle_favorite("strings01")
        external.save()
        await pilot.press("right", "down", "left", "down", "0")
        reloaded = State.load(workspace)
        assert reloaded.favorites == {"strings01"}
        assert reloaded.daily_goals == {"new": 3, "review": 4, "challenge": 0}
        await pilot.resize_terminal(40, 16)
        await pilot.pause()
        assert panel.max_scroll_y == 0
        await pilot.press("up", "0", "up", "0", "left", "enter")
        assert app.screen is screen
        assert "所有目标已关闭" in str(
            screen.query_one("#plan-summary", Static).render()
        )
        await pilot.press("down", "right", "enter")
        await pilot.pause()
        assert outcomes == ["start"]


@pytest.mark.parametrize(
    "key,result", [("escape", None), ("f4", "map"), ("f5", "stats")]
)
async def test_navigation_does_not_start_plan(workspace, key, result):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        outcomes = []
        app.push_screen(PlanModal(app), outcomes.append)
        await pilot.pause()
        await pilot.press(key)
        await pilot.pause()
        assert outcomes == [result]
