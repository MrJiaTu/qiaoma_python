"""检查编辑、打卡、复习队列与常规学习进度的交互。"""

from __future__ import annotations

import pytest

import qiaoma.screens.exercise as exercise_module
from qiaoma.app import QiaomaApp
from qiaoma.core.state import State
from qiaoma.screens.learning import ReviewModal, StatsModal


async def wait_until(pilot, predicate):
    for _ in range(40):
        if predicate():
            return
        await pilot.pause(0.05)
    assert predicate()


async def test_opening_hints_never_submits_or_shows_answer(workspace, monkeypatch):
    monkeypatch.setattr(exercise_module, "CHECK_DEBOUNCE_SECONDS", 0.03)
    app = QiaomaApp(workspace)
    async with app.run_test(size=(80, 24)) as pilot:
        screen = app.screen
        await pilot.press("f1")
        assert "先算出总价" in str(screen.hint_panel.render())
        assert "再用减法" not in str(screen.hint_panel.render())
        await pilot.press("f1")
        assert "再用减法" in str(screen.hint_panel.render())
        await pilot.press("f1")
        assert not screen.hint_panel.display
        await pilot.press("f5")
        assert isinstance(app.screen, StatsModal)
        await pilot.press("escape")
        assert State.load(workspace).stats(app.manifest).attempts == 0


async def test_manual_check_cancels_pending_auto_check(workspace, monkeypatch):
    monkeypatch.setattr(exercise_module, "CHECK_DEBOUNCE_SECONDS", 0.5)
    app = QiaomaApp(workspace)
    async with app.run_test(size=(80, 24)) as pilot:
        screen = app.screen
        screen.editor.load_text("change = 0")
        await pilot.pause()
        await pilot.press("ctrl+s")
        await pilot.pause(0.8)  # 覆盖自动检查的防抖周期
        await app.workers.wait_for_complete()
        state = State.load(workspace)
        assert state.stats(app.manifest).attempts == 1
        assert state.mistakes == {"variables01"}
        await pilot.press("f7")
        assert isinstance(app.screen, ReviewModal)
        await pilot.press("enter")
        assert screen.exercise_id == "variables01"
        assert "错题" in str(screen.query_one("#title-bar").render())


async def test_review_preserves_cursor_and_stops_after_last(workspace, monkeypatch):
    monkeypatch.setattr(exercise_module, "ADVANCE_DELAY_SECONDS", 0.08)
    state = State.load(workspace)
    state.set_current("strings01")
    state.record_result("variables01", "failed")
    state.save()
    app = QiaomaApp(workspace, review_source="mistakes")
    async with app.run_test(size=(80, 24)) as pilot:
        screen = app.screen
        assert screen.exercise_id == "variables01"
        await pilot.press("f6", "ctrl+s")
        await wait_until(pilot, lambda: not app.state.mistakes)
        await pilot.pause(0.25)
        assert screen.exercise_id == "variables01"
        assert "复习完成" in str(screen.result_panel.render())
        state = State.load(workspace)
        assert state.current_id == "strings01"
        assert state.favorites == {"variables01"}
        assert state.is_done("variables01")
        await pilot.press("f8")
        assert screen.exercise_id == "strings01"


async def test_after_graduation_review_advances_only_through_favorites(
    workspace, monkeypatch
):
    monkeypatch.setattr(exercise_module, "ADVANCE_DELAY_SECONDS", 0.08)
    state = State.load(workspace)
    state.completed.update(["variables01", "variables02", "strings01"])
    state.favorites.update(["variables01", "strings01"])
    state.save()
    app = QiaomaApp(workspace, review_source="favorites")
    async with app.run_test(size=(80, 24)) as pilot:
        screen = app.screen
        await pilot.press("ctrl+s")
        await wait_until(pilot, lambda: screen.exercise_id == "strings01")
        assert state.favorites == State.load(workspace).favorites
        assert state.current_id == State.load(workspace).current_id


@pytest.mark.parametrize("key", ["ctrl+q", "escape"])
async def test_quick_exit_keeps_last_edit_without_checking(workspace, key, monkeypatch):
    monkeypatch.setattr(exercise_module, "CHECK_DEBOUNCE_SECONDS", 600)
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        await pilot.press("x", key)
    path = app.manifest.exercise("variables01").path(workspace)
    assert path.read_text(encoding="utf-8").startswith("xchange")
    assert State.load(workspace).stats(app.manifest).attempts == 0


async def test_tui_preserves_cli_progress_while_open(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        other = State.load(workspace)
        other.record_result("strings01", "passed")
        other.toggle_favorite("strings01")
        other.save()
        await pilot.press("f6")
        saved = State.load(workspace)
        assert saved.is_done("strings01")
        assert saved.favorites == {"variables01", "strings01"}
        assert saved.stats(app.manifest).passes == 1


async def test_review_advances_after_stats_close(workspace, monkeypatch):
    monkeypatch.setattr(exercise_module, "ADVANCE_DELAY_SECONDS", 0.4)
    state = State.load(workspace)
    state.favorites.update(["variables01", "strings01"])
    state.save()
    app = QiaomaApp(workspace, review_source="favorites")
    async with app.run_test(size=(80, 24)) as pilot:
        screen = app.screen
        await pilot.press("ctrl+s")
        await wait_until(pilot, lambda: app.state.is_done("variables01"))
        await pilot.press("f5")
        await pilot.pause(0.6)
        assert isinstance(app.screen, StatsModal)
        assert screen.exercise_id == "variables01"
        await pilot.press("escape")
        await wait_until(pilot, lambda: screen.exercise_id == "strings01")
