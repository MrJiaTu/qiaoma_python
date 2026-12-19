"""专项练习以本地判题记录为依据，保留课程的解锁和续学规则。"""

import json

from textual.widgets import OptionList, Static

from qiaoma.app import QiaomaApp
from qiaoma.core.manifest import Exercise, Manifest, Topic, load_manifest
from qiaoma.core.state import State
from qiaoma.screens.learning import ReviewModal


def test_failed_counts_survive_correction_without_inventing_history(workspace):
    path = workspace / "state.json"
    path.write_text('{"mistakes":["variables01"]}', encoding="utf-8")
    state = State.load(workspace)
    course = load_manifest(workspace)
    current = course.exercise("variables01")
    assert state.review_exercises(course, "targeted") == [current]
    assert state.recommendation_reason(course, current) == "待订正"
    assert state.failure_counts == {}

    for status in ("failed", "blocked", "failed", "passed"):
        state.record_result(current.id, status)
    state.save()
    restored = State.load(workspace)
    assert json.loads(path.read_text())["failure_counts"] == {"variables01": 2}
    assert not restored.mistakes
    assert restored.stats(course).attempts == 3
    assert restored.failure_counts[current.id] == 2
    assert "2 次" in restored.recommendation_reason(course, current)
    assert restored.review_exercises(course, "targeted") == course.exercises[:2]


def test_targeted_ranking_cap_and_legacy_review_order(workspace):
    course = Manifest([], [Exercise(f"e{i}", f"t{i}") for i in range(7)])
    state = State.load(workspace)
    assert state.review_exercises(course, "targeted") == []
    for i, count in enumerate([1, 2, 3, 2, 5, 4, 1]):
        for _ in range(count):
            state.record_result(f"e{i}", "failed")
        if i >= 4:
            state.record_result(f"e{i}", "passed")
    assert [e.id for e in state.review_exercises(course, "targeted")] == [
        "e2",
        "e1",
        "e3",
        "e0",
        "e4",
    ]
    assert [e.id for e in state.review_exercises(course)] == ["e0", "e1", "e2", "e3"]


def test_reinforces_unlocked_siblings_without_duplicating_topics(workspace):
    course = Manifest(
        [],
        [Exercise(topic + str(i), topic) for topic in "abc" for i in range(5)],
    )
    state = State.load(workspace)
    for key in ("a0", "b0"):
        state.mark_done(key)
    for key in ("a1", "b1", "b1", "missing", "c3", "c3"):
        state.record_result(key, "failed")
    for key in ("a1", "b1"):
        state.record_result(key, "passed")
    # b 失败次数更多，优先推荐 b2。c3 尚未解锁，不能因此推荐 c0。
    queue = state.review_exercises(course, "targeted")
    assert [ex.id for ex in queue] == ["b1", "b2", "a2"]
    assert "同课题" in state.recommendation_reason(course, queue[1])
    assert all(state.is_unlocked(course, ex) for ex in queue)


async def test_targeted_tab_works_in_both_directions_and_preserves_cursor(workspace):
    state = State.load(workspace)
    state.set_current("strings01")
    state.record_result("variables01", "failed")
    state.save()
    app = QiaomaApp(workspace)
    async with app.run_test(size=(48, 16)) as pilot:
        editor = app.screen
        await pilot.press("f7", "shift+tab")
        assert isinstance(app.screen, ReviewModal)
        assert app.screen.source == "targeted"
        choices = app.screen.query_one(OptionList)
        assert choices.option_count == 1 and choices.size.height >= 3
        assert "待订正" in str(choices.get_option_at_index(0).prompt)
        await pilot.press("tab", "tab", "tab", "enter")
        assert app.screen is editor
        assert editor.exercise_id == "variables01"
        assert State.load(workspace).current_id == "strings01"
        await pilot.press("f8")
        assert editor.exercise_id == "strings01"


async def test_targeted_empty_and_stats_summary(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        await pilot.press("f7", "tab", "tab", "enter")
        assert app.screen.source == "targeted"
        assert app.screen.query_one(OptionList).get_option_at_index(0).disabled
        await pilot.press("escape")
        app.state.record_result("strings01", "failed")
        await pilot.press("f5")
        review = app.screen.query_one("#stats-review", Static)
        assert "专项练习 1" in str(review.render())


def test_core_achievement_requires_all_non_practice_exercises(workspace):
    course = load_manifest(workspace)
    state = State.load(workspace)
    for ex in course.exercises:
        state.mark_done(ex.id)
    assert "主课通关" not in state.stats(course).achievements
    project = Exercise("ledger01", "ledger")
    practice = Topic("ledger", "记账本", "实战")
    course.topics.append(practice)
    course.exercises.append(project)
    badges = state.stats(course).achievements
    assert "主课通关" in badges and "全课通关" not in badges
    state.mark_done(project.id)
    assert "全课通关" in state.stats(course).achievements
    assert "主课通关" not in state.stats(Manifest([practice], [project])).achievements
    state.completed.discard("variables01")
    assert "主课通关" not in state.stats(course).achievements
