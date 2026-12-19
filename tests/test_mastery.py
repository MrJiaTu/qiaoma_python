"""复习排期、独立性和每日目标的持久化规则。"""

import json
from datetime import date, timedelta

import pytest

from qiaoma.core.manifest import load_manifest
from qiaoma.core.state import State

EX = "variables01"
START = date(2025, 12, 31)
DAY = timedelta(days=1)


def test_interval_progression_only_after_independent_due_reviews(workspace):
    state = State.load(workspace)
    assert state.mastery(EX) == "未学习"
    assert state.independent(EX) is None
    state.record_result(EX, "passed", today=START)
    assert state.independent(EX) is True
    assert state.mastery(EX) == "独立完成"
    day = START
    for interval in (1, 3, 7, 14, 30, 30):
        state.save()
        state = State.load(workspace)
        due = day + interval * DAY
        assert state.due_date(EX) == due
        # 提前练习、到期后原样重查旧答案都不能升级或推迟排期。
        state.record_result(EX, "passed", today=due - DAY, review=True)
        state.record_result(EX, "passed", today=due)
        assert state.due_date(EX) == due
        assert state.daily_counts(today=due)["review"] == 0
        if interval == 1:
            assert state.mastery(EX) == "独立完成"
        day = due + 2 * DAY
        state.record_result(EX, "passed", today=day, review=True)
        assert state.mastery(EX) == "已掌握"
        assert state.daily_counts(today=day)["review"] == 1
        assert state.first_pass(EX) == START
        assert state.last_attempt(EX) == day


@pytest.mark.parametrize("level", [1, 2, 3])
def test_help_survives_restart_and_failed_checks(workspace, level):
    state = State.load(workspace)
    state.record_help(EX, level)
    state.record_help(EX, level)
    state.record_result(EX, "blocked", today=START)
    assert state.attempts_on(START) == 0
    assert state.last_attempt(EX) is None
    state.record_result(EX, "failed", today=START)
    assert state.mastery(EX) == "待订正"
    assert state.due_date(EX) is None
    state.save()
    state = State.load(workspace)
    state.record_result(EX, "passed", today=START)
    state.record_result(EX, "passed", today=START + DAY)
    assert state.mastery(EX) == "已完成"
    assert state.independent(EX) is False
    assert state.due_date(EX) == START + DAY
    assert state.help_counts(EX)[level - 1] == sum(state.help_counts(EX)) == 2
    state.record_result(EX, "passed", today=START + DAY, review=True)
    assert state.mastery(EX) == "已掌握"
    assert state.independent(EX) is False
    assert state.help_counts(EX)[level - 1] == 2


def test_assisted_review_not_promoted_or_counted_by_rechecking(workspace):
    state = State.load(workspace)
    state.record_result(EX, "passed", today=START)
    state.record_help(EX, 1)
    state.record_help(EX, 2)
    state.record_help(EX, 3)
    day = START + DAY
    state.record_result(EX, "passed", today=day)
    state.save()
    state = State.load(workspace)
    for _ in range(2):
        state.record_result(EX, "passed", today=day, review=True)
    assert state.help_counts(EX) == (1, 1, 1)
    assert state.mastery(EX) == "已完成"
    assert state.independent(EX) is True
    assert state.daily_counts(today=day)["review"] == 0
    assert state.due_date(EX) == day + DAY


def test_failed_review_keeps_unlock_and_restarts_at_one_day(workspace):
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    state.record_result(EX, "passed", today=START)
    state.record_result(EX, "passed", today=START + DAY, review=True)
    assert state.mastery(EX) == "已掌握"
    day = START + 4 * DAY
    state.record_result(EX, "failed", today=day, review=True)
    state.save()
    state = State.load(workspace)
    assert state.is_done(EX)
    assert state.is_unlocked(manifest, manifest.exercise("variables02"))
    assert state.mastery(EX) == "待订正"
    assert state.due_exercises(manifest, today=day) == [manifest.exercise(EX)]
    state.record_result(EX, "passed", today=day)
    assert state.mastery(EX) == "已完成"
    assert state.due_date(EX) == day
    state.record_result(EX, "passed", today=day, review=True)
    assert state.mastery(EX) == "独立完成"
    assert state.daily_counts(today=day)["review"] == 1
    assert state.due_date(EX) == day + DAY
    state.record_result(EX, "passed", today=day + DAY, review=True)
    assert state.mastery(EX) == "已掌握"


def test_legacy_completions_do_not_invent_dates_or_independence(workspace):
    manifest = load_manifest(workspace)
    legacy = {"completed": [EX, "removed"], "activity": {"2025-12-30": {"passed": 3}}}
    (workspace / "state.json").write_text(json.dumps(legacy), encoding="utf-8")
    state = State.load(workspace)
    assert state.mastery(EX) == "已完成"
    assert state.last_attempt(EX) is state.due_date(EX) is None
    assert state.attempts_on(START - DAY) == 3
    assert state.daily_counts(today=START - DAY)["new"] == 0
    state.record_result(EX, "passed", today=START)
    assert state.review_exercises(manifest, "due", today=START) == [
        manifest.exercise(EX)
    ]
    state.record_result(EX, "passed", today=START, review=True)
    state.save()
    state = State.load(workspace)
    assert state.independent(EX) is state.first_pass(EX) is None
    assert state.daily_counts(today=START)["review"] == 1
    assert state.mastery(EX) == "独立完成"
    assert state.due_date(EX) == START + DAY
    state.record_result(EX, "passed", today=START + DAY, review=True)
    assert state.mastery(EX) == "已掌握"


def test_due_list_prioritizes_oldest_and_uses_course_order_for_ties(workspace):
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    state.record_result("strings01", "passed", today=START)
    state.record_result("variables02", "passed", today=START + DAY)
    state.record_result(EX, "passed", today=START + DAY)
    assert not state.due_exercises(manifest, today=START)
    due = state.due_exercises(manifest, today=START + 2 * DAY)
    assert [ex.id for ex in due] == ["strings01", EX, "variables02"]


def test_daily_goals_and_unique_categories_survive_refresh(workspace):
    state = State.load(workspace)
    assert state.daily_goals == {"new": 4, "review": 3, "challenge": 1}
    other = State.load(workspace)
    other.daily_goals = {"new": 0, "review": 2, "challenge": 2}
    other.record_result(EX, "passed", today=START, difficulty="基础")
    other.record_result("strings01", "passed", today=START, difficulty="挑战")
    other.record_result("strings01", "passed", today=START)
    other.record_result("strings01", "passed", today=START, review=True)
    other.record_help("variables02", 1)
    other.save()
    state = state.refreshed()
    assert state.daily_goals == other.daily_goals
    assert state.help_counts("variables02") == (1, 0, 0)
    assert state.daily_counts(today=START) == {"new": 1, "review": 0, "challenge": 1}
    assert state.attempts_on(START) == 4
    for _ in range(2):
        state.record_result(
            "strings01", "passed", today=START + DAY, review=True, difficulty="挑战"
        )
    state.save()
    assert other.refreshed().daily_counts(today=START + DAY) == {
        "new": 0,
        "review": 1,
        "challenge": 0,
    }


def test_invalid_input_never_modifies_progress(workspace):
    state = State.load(workspace)
    with pytest.raises(ValueError):
        state.record_result(EX, "invalid", today=START)
    with pytest.raises(ValueError):
        state.record_help(EX, 4)
    assert state.mastery(EX) == "未学习"
    assert state.attempts_on(START) == 0
    assert state.help_counts(EX) == (0, 0, 0)
