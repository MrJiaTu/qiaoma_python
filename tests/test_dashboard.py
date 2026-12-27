"""学习面板的七日记录、下一目标和窄屏交互。"""

from datetime import date, timedelta

from textual.containers import VerticalScroll
from textual.widgets import Static

from qiaoma.app import QiaomaApp
from qiaoma.cli import main
from qiaoma.core.manifest import load_manifest
from qiaoma.core.state import State
from qiaoma.widgets.stats import format_stats


def test_week_uses_local_dates_and_counts_retries(workspace):
    state = State.load(workspace)
    today = date(2026, 1, 3)
    for offset in (-7, -6, -6, -3, 0, 1):
        state.record_result(
            "variables01", "failed", today=today + timedelta(days=offset)
        )
    state.record_result("variables01", "passed", today=today)
    state.record_result("strings01", "blocked", today=today)
    stats = state.stats(load_manifest(workspace), today=today)

    assert stats.recent[0] == (date(2025, 12, 28), 2)
    assert stats.recent[-1] == (today, 2)
    assert [count for _, count in stats.recent] == [2, 0, 0, 1, 0, 0, 2]
    assert stats.attempts == 6 and stats.passes == 1
    text = format_stats(stats, width=80).plain
    assert "12/28" in text and "01/03" in text and "今天" in text
    assert "共 5 次检查" in text and "累计检查 6 次" in text


def test_legacy_progress_has_no_invented_activity_or_unreachable_goal(
    workspace, capsys
):
    (workspace / "state.json").write_text(
        '{"completed":["variables01"]}', encoding="utf-8"
    )
    main(["-w", str(workspace), "stats"])
    out = capsys.readouterr().out
    assert "1/3" in out and "今日待打卡" in out and "共 0 次" in out
    assert "首题通过" in out and "再通过 2 题" in out and "全课通关" in out
    assert "十题达成" not in out


def test_after_graduation_next_goal_uses_current_streak(workspace):
    state = State.load(workspace)
    course = load_manifest(workspace)
    for ex in course.exercises:
        state.mark_done(ex.id)
    today = date(2026, 1, 9)
    for offset in (10, 11, 12):
        state.record_result(
            "variables01", "passed", today=today - timedelta(days=offset)
        )
    state.record_result("variables01", "passed", today=today)
    assert "再连续打卡 6 天" in state.stats(course, today=today).next_goal
    for offset in range(1, 7):
        state.record_result(
            "variables01", "passed", today=today - timedelta(days=offset)
        )
    assert state.stats(course, today=today).next_goal is None


async def test_f5_counts_only_available_reviews_and_scrolls_on_small_terminals(
    workspace,
):
    app = QiaomaApp(workspace)
    async with app.run_test(size=(80, 26)) as pilot:
        app.state.favorites.update({"variables01", "variables02", "removed"})
        app.state.record_result("strings01", "failed")
        editor = app.screen
        await pilot.press("f5")
        await pilot.pause()
        panel = app.screen.query_one(VerticalScroll)
        assert panel.max_scroll_y == 0
        review = str(panel.query_one("#stats-review", Static).render())
        assert "错题本 1" in review and "收藏夹 1" in review
        await pilot.resize_terminal(48, 16)
        await pilot.pause()
        assert panel.max_scroll_y > 0
        await pilot.press("end")
        await pilot.pause()
        assert panel.scroll_y == panel.max_scroll_y > 0
        await pilot.press("home")
        await pilot.pause()
        assert panel.scroll_y == 0
        await pilot.press("escape")
        assert app.screen is editor
