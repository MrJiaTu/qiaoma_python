"""80 列终端下的打卡概览和复习选题。"""

from pathlib import Path

from textual.widgets import OptionList, Static

from qiaoma.app import QiaomaApp
from qiaoma.screens.learning import ReviewModal, StatsModal
from qiaoma.widgets.stats import format_stats


async def test_stats_uses_current_progress(workspace: Path):
    app = QiaomaApp(workspace)
    async with app.run_test(size=(80, 24)) as pilot:
        editor = app.screen
        assert "今日待打卡" in format_stats(app.state.stats(app.manifest)).plain
        app.state.record_result("variables01", "passed")
        app.push_screen(StatsModal(app))
        await pilot.pause()
        text = str(app.screen.query_one("#stats-summary", Static).render())
        assert "今日已打卡" in text and "1/3" in text and "首题通过" in text
        await pilot.press("escape")
        assert app.screen is editor


async def test_review_starts_from_selected_source_and_row(workspace: Path):
    app = QiaomaApp(workspace)
    selected = []
    async with app.run_test(size=(80, 24)) as pilot:
        app.state.record_result("strings01", "failed")
        app.state.favorites.update({"variables01", "variables02", "strings01"})
        app.push_screen(ReviewModal(app), selected.append)
        await pilot.pause()
        assert app.screen.source == "mistakes"
        await pilot.press("tab")
        choices = app.screen.query_one(OptionList)
        assert choices.option_count == 2  # 未解锁的 variables02 不可选
        await pilot.press("down", "enter")
        assert selected == [("favorites", "strings01")]


async def test_review_defaults_to_favorites_when_no_mistakes(workspace: Path):
    app = QiaomaApp(workspace)
    selected = []
    async with app.run_test(size=(80, 24)) as pilot:
        app.state.toggle_favorite("variables01")
        app.push_screen(ReviewModal(app), selected.append)
        await pilot.pause()
        assert app.screen.source == "favorites"
        await pilot.press("shift+tab", "enter")
        assert app.screen.source == "mistakes"
        assert not selected
        await pilot.press("escape")
        assert selected == [None]
