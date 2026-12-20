"""复习反馈说明本轮计分原因，和首次独立完成、历史求助次数分开。"""

from datetime import date, timedelta

import pytest

from qiaoma.app import QiaomaApp
from qiaoma.core.review import review_status
from qiaoma.core.runner import CheckResult
from qiaoma.core.state import State
from qiaoma.core.workspace import init_workspace

EX = "variables01"
DAY = timedelta(days=1)


@pytest.fixture
def course(tmp_path):
    return init_workspace(tmp_path / "student")


def test_review_dates_distinguish_legacy_due_and_upcoming():
    today = date.today()
    assert review_status(None) == "待首次复习"
    assert review_status(today - DAY) == f"复习已逾期（原定 {today - DAY}）"
    assert review_status(today) == "今天到期"
    assert review_status(today + DAY) == f"下次复习 {today + DAY}"


def submit(screen):
    screen._apply_result(screen._revision, CheckResult("passed", ""))
    return str(screen.result_panel.render())


@pytest.mark.parametrize("key", ["f1", "ctrl+r", "f10"])
async def test_review_feedback_uses_only_this_rounds_help(course, key):
    state = State.load(course)
    state.record_help(EX, 1)
    state.record_result(EX, "passed", today=date.today() - DAY)
    state.save()
    app = QiaomaApp(course, review_source="due")
    async with app.run_test() as pilot:
        screen = app.screen
        await pilot.press(key)
        if key != "f1":
            await pilot.press("escape")
        feedback = submit(screen)
        assert "本轮复习完成" in feedback
        assert ("未计入今日独立复习" in feedback) == (key != "f10")
        assert State.load(course).daily_counts()["review"] == int(key == "f10")

        # 再查一次刚刚通过的副本，不应重复解释为本轮求助。
        recheck = submit(screen)
        assert "重复检查不改变排期" in recheck
        assert "未计入今日独立复习" not in recheck


async def test_rechecking_saved_solution_does_not_postpone_overdue_item(course):
    state = State.load(course)
    state.record_result(EX, "passed", today=date.today() - 2 * DAY)
    state.save()
    app = QiaomaApp(course)
    async with app.run_test():
        screen = app.screen
        screen.load_exercise(EX)
        feedback = submit(screen)
        assert "复习已逾期" in feedback and "F7 → D" in feedback
        assert "下次复习" not in feedback
        assert State.load(course).due_date(EX) == date.today() - DAY


async def test_same_day_correction_counts_once_without_inventing_help(course):
    state = State.load(course)
    state.record_result(EX, "passed")
    state.record_result(EX, "failed")
    state.save()
    app = QiaomaApp(course, review_source="due")
    async with app.run_test():
        feedback = submit(app.screen)
        assert "不重复计入复习目标" in feedback
        assert "看过提示" not in feedback
        assert State.load(course).daily_counts() == {
            "new": 1,
            "review": 0,
            "challenge": 0,
        }


async def test_help_rules_and_report_navigation_visible_before_review(course):
    state = State.load(course)
    state.mark_done(EX)
    state.save()
    app = QiaomaApp(course, show_plan=True)
    async with app.run_test() as pilot:
        await pilot.pause()
        keys = str(app.screen.query_one("#plan-keys").render())
        assert "F5 统计" in keys and "Tab 报告" in keys
        assert "独立通过" in str(app.screen.query_one("#plan-summary").render())
        await pilot.press("escape", "f7", "d")
        note = str(app.screen.query_one("#review-note").render())
        assert "独立副本" in note and "F10 不计" in note
        await pilot.press("tab")
        assert "原文件" in str(app.screen.query_one("#review-note").render())


async def test_welcome_explains_warmup_checks_and_help_before_recording(course):
    app = QiaomaApp(course, show_welcome=True)
    async with app.run_test() as pilot:
        await pilot.pause()
        assert "正式练习" in str(app.screen.query_one("#welcome-body").render())
        assert "热身按 Enter 检查" in str(
            app.screen.query_one("#welcome-note").render()
        )
        await pilot.press("enter", "f1", "*", "enter")
        summary = str(app.screen.query_one("#welcome-body").render())
        assert "查手册，不计求助" in summary
        assert "看提示，计入求助" in summary and "看参考解答，计入求助" in summary
        assert State.load(course).help_counts(EX) == (0, 0, 0)
