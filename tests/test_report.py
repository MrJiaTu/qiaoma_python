"""F5 学习报告、命令行共用展示和 F7 到期复习。"""

from datetime import date, timedelta

from rich.cells import cell_len
from textual.containers import VerticalScroll
from textual.widgets import OptionList, Static

from qiaoma.app import QiaomaApp
from qiaoma.core.manifest import load_manifest
from qiaoma.core.report import build_report
from qiaoma.core.state import State
from qiaoma.screens.learning import ReviewModal
from qiaoma.widgets.stats import format_report


def test_report_separates_first_pass_from_mastery_and_legacy_records(workspace):
    course = load_manifest(workspace)
    state = State.load(workspace)
    state.mark_done("variables01")  # 旧记录，无首次通过信息
    day = date(2026, 1, 1)
    state.record_result("variables02", "passed", today=day)
    for level in (1, 2, 3):
        state.record_help("strings01", level)
    state.record_result("strings01", "passed", today=day)
    tomorrow = day + timedelta(days=1)
    state.record_result("variables02", "passed", today=tomorrow, review=True)
    state.record_help("removed", 3)
    state.record_result("removed", "passed", today=tomorrow)

    report = build_report(state, course, today=tomorrow)
    assert (report.independent, report.tracked, report.independent_rate) == (
        1,
        2,
        "50%",
    )
    assert (report.hints, report.references) == (2, 1)
    assert report.due == 2
    variables, strings = report.topics
    assert (variables.total, variables.completed, variables.mastered) == (2, 2, 1)
    assert (strings.total, strings.completed, strings.mastered) == (1, 1, 0)
    text = format_report(state, course, today=tomorrow, width=40).plain
    assert "今日待复习 2 题" in text
    assert "查看提示 2 次" in text and "参考解答 1 次" in text
    assert max(map(cell_len, text.splitlines())) <= 40


def test_report_heatmap_has_30_local_days_even_across_years(workspace):
    state = State.load(workspace)
    course = load_manifest(workspace)
    day = date(2026, 1, 5)
    for offset in (-30, -29, -29, -2, 0, 1):
        state.record_result("variables01", "failed", today=day + timedelta(days=offset))
    state.record_result("strings01", "blocked", today=day)
    report = build_report(state, course, today=day)
    assert len(report.recent) == 30
    assert report.recent[0] == (date(2025, 12, 7), 2)
    assert report.recent[-1] == (day, 1)
    assert sum(n for _, n in report.recent) == 4
    text = format_report(state, course, today=day).plain
    assert "活跃 3 天" in text and "暂无首通记录" in text


def test_weak_topics_prioritize_pending_then_historical_failures(workspace):
    course = load_manifest(workspace)
    state = State.load(workspace)
    assert not build_report(state, course).weak_topics
    state.mistakes.add("variables01")  # 旧错题没有次数记录
    for _ in range(3):
        state.record_result("strings01", "failed")
    state.record_result("removed", "failed")
    assert [t.name for t in build_report(state, course).weak_topics] == [
        "字符串",
        "变量与类型",
    ]
    state.record_result("strings01", "passed")
    first, second = build_report(state, course).weak_topics
    assert (first.name, first.pending, first.failures) == ("变量与类型", 1, 0)
    assert (second.name, second.pending, second.failures) == ("字符串", 0, 3)


async def test_report_switches_and_scrolls_on_small_terminals(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test(size=(48, 16)) as pilot:
        app.state.mark_done("variables01")
        editor = app.screen
        await pilot.press("f5")
        panel = app.screen.query_one(VerticalScroll)
        review = panel.query_one("#stats-review", Static)
        assert "今日待复习 1 题" in str(review.render())
        await pilot.press("tab")
        assert not review.display
        content = str(panel.query_one("#stats-summary", Static).render())
        assert "近 30 天" in content and "变量与类型" in content
        await pilot.press("end")
        await pilot.pause()
        assert panel.scroll_y > 0
        await pilot.press("shift+tab")
        await pilot.pause()
        assert panel.scroll_y == 0 and review.display
        assert "近 7 天" in str(panel.query_one("#stats-summary", Static).render())
        await pilot.press("escape")
        assert app.screen is editor


async def test_due_shortcut_preserves_tab_order_and_returns_selection(workspace):
    app = QiaomaApp(workspace)
    picked = []
    async with app.run_test(size=(48, 16)) as pilot:
        app.state.record_result("variables01", "failed")
        app.state.mark_done("strings01")
        app.push_screen(ReviewModal(app), picked.append)
        await pilot.pause()
        assert app.screen.source == "mistakes"
        await pilot.press("d")
        assert app.screen.source == "due"
        assert app.screen.query_one(OptionList).get_option_at_index(0).id == "strings01"
        await pilot.press("shift+tab")
        assert app.screen.source == "targeted"
        await pilot.press("tab")
        assert app.screen.source == "mistakes"
        await pilot.press("d", "enter")
        assert picked == [("due", "strings01")]


async def test_empty_due_queue_cannot_start_review(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        await pilot.press("f7", "d", "enter")
        assert app.screen.source == "due"
        assert app.screen.query_one(OptionList).get_option_at_index(0).disabled
