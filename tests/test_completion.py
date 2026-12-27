"""实际键盘流程与通关反馈。"""

import pytest

from qiaoma.app import QiaomaApp
from qiaoma.core.runner import CheckResult
from qiaoma.core.state import State
from qiaoma.screens import exercise
from qiaoma.screens.exercise import Shortcuts
from qiaoma.widgets.progress import StudySummary


async def test_hold_after_pass_survives_dashboard_and_advances_once(
    workspace, monkeypatch
):
    monkeypatch.setattr(exercise, "ADVANCE_DELAY_SECONDS", 0.6)
    app = QiaomaApp(workspace)
    async with app.run_test(size=(110, 28)) as pilot:
        screen = app.screen
        panel = screen.result_panel
        assert screen.query_one(StudySummary).display
        assert "年龄计算" not in str(panel.render())
        await pilot.press("ctrl+s")
        for _ in range(40):
            if panel.has_class("passed"):
                break
            await pilot.pause(0.05)
        assert "首次通过" in str(panel.border_title)
        assert "首题通过" in str(panel.render())
        assert "下一题" in str(panel.render()) and "年龄计算" in str(panel.render())
        await pilot.press("f9", "f5", "escape")
        await pilot.pause(0.8)
        assert "已暂停" in str(panel.border_subtitle)
        assert screen.exercise_id == "variables01"
        await pilot.resize_terminal(80, 26)
        await pilot.pause()
        assert not screen.query_one(StudySummary).display
        await pilot.press("f9")
        assert screen.exercise_id == "variables02"
        assert app.state.stats(app.manifest).attempts == 1


async def test_rechecking_and_editing_do_not_replay_rewards(workspace, monkeypatch):
    monkeypatch.setattr(exercise, "CHECK_DEBOUNCE_SECONDS", 600)
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        panel = screen.result_panel
        screen._apply_result(screen._revision, CheckResult("failed", "错误\n试试减法"))
        assert "错题本" in str(panel.border_title)
        assert "试试减法" in str(panel.render())
        screen._apply_result(screen._revision, CheckResult("passed", "通过"))
        assert "错题订正" in str(panel.border_title)
        assert "已移出错题本" in str(panel.render())
        await pilot.press("f9")
        await pilot.press("x")
        assert "编辑中" in str(panel.border_title)
        assert not panel.border_subtitle
        await pilot.press("f9")
        assert screen.exercise_id == "variables01"
        # 撤回刚刚插入的 x 后实际复查，编辑中的代码不能直接接受旧结果。
        await pilot.press("backspace", "ctrl+s")
        await app.workers.wait_for_complete()
        assert "再次通过" in str(panel.border_title)
        assert "解锁成就" not in str(panel.render())
        assert app.state.stats(app.manifest).attempts == 3


@pytest.mark.parametrize("all_done", [False, True])
async def test_topic_and_graduation_feedback(workspace, all_done):
    state = State.load(workspace)
    state.mark_done("variables01")
    if all_done:
        # 全课最后做完的可以是课程中间的一道题。
        state.mark_done("strings01")
    state.save()
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        assert screen.exercise_id == "variables02"
        screen._apply_result(screen._revision, CheckResult("passed", "通过"))
        await pilot.pause()
        panel = screen.result_panel
        if all_done:
            assert "全课通关" in str(panel.border_title)
            assert "恭喜毕业" in str(panel.render())
            assert screen._next_id is None
        else:
            assert "课题通关" in str(panel.border_title)
            assert screen._next_id == "strings01"


async def test_shortcuts_respond_to_mouse_and_keyboard(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test(size=(80, 26)) as pilot:
        screen = app.screen
        await pilot.pause()
        await pilot.click(Shortcuts, offset=(4, 0))
        await pilot.pause()
        assert screen.hint_panel.display
        await pilot.press("f1")
        assert "再用减法" in str(screen.hint_panel.render())
