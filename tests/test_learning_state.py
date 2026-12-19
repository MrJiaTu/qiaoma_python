"""学习记录、错题本和收藏。"""

from datetime import date, timedelta
from pathlib import Path

import pytest

from qiaoma.core.manifest import Exercise, Manifest, load_manifest
from qiaoma.core.state import State


def test_existing_progress_without_activity(workspace: Path):
    (workspace / "state.json").write_text(
        '{"completed": ["variables01", "removed"], "current": "variables02"}',
        encoding="utf-8",
    )
    state = State.load(workspace)
    state.save()
    restored = State.load(workspace)
    assert restored.current_id == "variables02"
    assert restored.completed == {"variables01", "removed"}
    assert not restored.mistakes and not restored.favorites
    stats = restored.stats(load_manifest(workspace))
    assert (stats.completed, stats.total) == (1, 3)
    assert stats.attempts == stats.passes == stats.active_days == stats.streak == 0
    assert stats.achievements == ("首题通过",)


def test_retries_count_without_undoing_progress(workspace: Path):
    manifest = load_manifest(workspace)
    state = State.load(workspace)
    day = date(2026, 1, 2)
    state.record_result("variables01", "blocked", today=day)
    assert not state.mistakes
    assert state.stats(manifest, today=day).active_days == 0
    state.record_result("variables01", "passed", today=day)
    state.record_result("variables01", "failed", today=day)
    state.record_result("variables01", "blocked", today=day)
    state.save()
    state = State.load(workspace)
    assert state.is_done("variables01")
    assert state.mistakes == {"variables01"}
    state.record_result("variables01", "passed", today=day)
    state.save()
    restored = State.load(workspace)
    assert not restored.mistakes
    stats = restored.stats(manifest, today=day)
    assert stats.completed == stats.active_days == stats.streak == 1
    assert stats.attempts == stats.today_attempts == 3
    assert stats.passes == 2


def test_check_in_streak_across_year_and_gap(workspace: Path):
    manifest = load_manifest(workspace)
    state = State.load(workspace)
    start = date(2025, 12, 29)
    for offset in range(7):
        day = start + timedelta(days=offset)
        state.record_result("variables01", "failed", today=day)
    state.save()
    state = State.load(workspace)
    stats = state.stats(manifest, today=date(2026, 1, 5))
    assert stats.today_attempts == stats.passes == 0
    assert stats.streak == stats.best_streak == stats.active_days == 7
    assert stats.achievements == ("连续打卡 3 天", "连续打卡 7 天")
    assert state.stats(manifest, today=date(2026, 1, 6)).streak == 0
    state.record_result("variables01", "passed", today=date(2026, 1, 6))
    stats = state.stats(manifest, today=date(2026, 1, 6))
    assert (stats.streak, stats.best_streak, stats.active_days) == (1, 7, 8)


def test_completion_badges_count_distinct_exercises(workspace: Path):
    state = State.load(workspace)
    manifest = Manifest(topics=[], exercises=[])
    assert not state.stats(manifest).achievements
    for number in range(100):
        exercise = Exercise(id=f"ex{number}", topic="test")
        manifest.exercises.append(exercise)
        state.mark_done(exercise.id)
    assert state.stats(manifest).achievements == (
        "首题通过",
        "十题达成",
        "百题达成",
        "全课通关",
    )


def test_review_only_lists_unlocked_known_exercises_in_order(workspace: Path):
    manifest = load_manifest(workspace)
    state = State.load(workspace)
    for exercise_id in ("strings01", "missing", "variables02", "variables01"):
        assert state.toggle_favorite(exercise_id)
        state.record_result(exercise_id, "failed")
    state.save()
    state = State.load(workspace)
    for source in ("mistakes", "favorites"):
        exercises = state.review_exercises(manifest, source)
        assert [ex.id for ex in exercises] == ["variables01", "strings01"]
    assert not state.toggle_favorite("strings01")
    state.record_result("variables01", "passed")
    assert [e.id for e in state.review_exercises(manifest)] == [
        "variables02",
        "strings01",
    ]
    assert [e.id for e in state.review_exercises(manifest, "favorites")] == [
        "variables01",
        "variables02",
    ]
    for ex in manifest.exercises:
        state.record_result(ex.id, "passed")
    assert "全课通关" in state.stats(manifest).achievements
    assert not state.review_exercises(manifest)


def test_failed_replace_keeps_previous_progress(workspace: Path, monkeypatch):
    state = State.load(workspace)
    state.mark_done("variables01")
    state.save()
    before = set(workspace.iterdir())
    state.mark_done("variables02")

    def fail_replace(self, target):
        raise OSError("写入失败")

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(OSError, match="写入失败"):
        state.save()
    assert State.load(workspace).completed == {"variables01"}
    assert set(workspace.iterdir()) == before
