"""课程地图的轨道导航、进度与题目状态。"""

from dataclasses import replace
from pathlib import Path

from textual.widgets import Label, ListView

from qiaoma.app import QiaomaApp
from qiaoma.core.manifest import load_manifest
from qiaoma.core.state import State
from qiaoma.core.workspace import init_workspace
from qiaoma.screens.exlist import ExerciseListModal, format_exercise_line
from qiaoma.screens.picker import TopicPickerScreen


async def test_late_picker_callback_after_exit_keeps_resume_position(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        await pilot.press("f4")
        picker = app.screen
        assert isinstance(picker, TopicPickerScreen)
        await pilot.press("ctrl+q")
    saved = (workspace / "state.json").read_bytes()
    # 两层对话框关闭时，上一轮的选题回调可能晚于退出事件。
    screen._on_picked("strings01")
    picker._on_exercise_chosen("strings01")
    assert screen.exercise_id == "variables01"
    assert (workspace / "state.json").read_bytes() == saved


async def test_repeated_enter_does_not_stack_topic_lists(workspace, wait_for_editor):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        editor = app.screen
        await pilot.press("f4", "down")
        picker = app.screen
        listing = picker.query_one(ListView)
        # 同一帧内的两个 Enter 都可能先由地图收到。
        listing.action_select_cursor()
        listing.action_select_cursor()
        await pilot.pause()
        assert isinstance(app.screen, ExerciseListModal)
        assert sum(isinstance(s, ExerciseListModal) for s in app.screen_stack) == 1
        await pilot.press("escape")
        assert app.screen is picker
        await pilot.press("enter", "enter")
        await wait_for_editor(pilot)
        assert app.screen is editor and editor.exercise_id == "strings01"
        await pilot.press("f4", "up", "enter", "enter")
        await wait_for_editor(pilot)
        assert app.screen is editor and editor.exercise_id == "variables01"


async def test_double_selection_does_not_close_editor(workspace, wait_for_editor):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        editor = app.screen
        await pilot.press("f4", "down", "enter")
        listing = app.screen.query_one(ListView)
        listing.action_select_cursor()
        listing.action_select_cursor()
        await wait_for_editor(pilot)
        assert app.screen is editor and editor.exercise_id == "strings01"
        assert State.load(workspace).current_id == "strings01"


async def test_repeated_open_or_cancel_only_changes_one_screen(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        editor = app.screen
        editor.action_topic_picker()
        editor.action_topic_picker()
        await pilot.pause()
        picker = app.screen
        assert sum(isinstance(s, TopicPickerScreen) for s in app.screen_stack) == 1
        picker.action_cancel()
        picker.action_cancel()
        await pilot.pause()
        assert app.screen is editor
        editor.action_exercise_list()
        editor.action_exercise_list()
        await pilot.pause()
        listing = app.screen
        assert sum(isinstance(s, ExerciseListModal) for s in app.screen_stack) == 1
        listing.action_cancel()
        listing.action_cancel()
        await pilot.pause()
        assert app.screen is editor


async def test_map_tracks_focus_and_drill_down(tmp_path: Path, wait_for_editor):
    """真实课程中从中级跳到算法，退回仍选中同一课题。"""
    app = QiaomaApp(init_workspace(tmp_path / "learn"), start_with_picker=True)
    topics = app.manifest.topics
    middle = next(t for t in topics if t.track == "中级")
    target = next(t for t in topics if t.track == "算法")
    app.state.set_current(app.manifest.exercises_for(middle.id)[0].id)
    app.state.mark_done("variables01")
    async with app.run_test(size=(48, 16)) as pilot:
        await pilot.pause()
        picker = app.screen
        assert isinstance(picker, TopicPickerScreen)
        listing = picker.query_one(ListView)
        assert listing.highlighted_child.topic_id == middle.id
        summary = str(picker.query_one("#tracks", Label).render())
        assert "初级 1/120" in summary and "中级 0/80" in summary

        await pilot.press("right")
        assert listing.highlighted_child.topic_id == target.id
        assert target.description in str(picker.query_one("#preview", Label).render())
        assert listing.size.height > 0
        assert not listing.highlighted_child.query_one(".meter").display
        await pilot.press("enter")
        assert isinstance(app.screen, ExerciseListModal)
        assert app.screen.topic_id == target.id
        assert app.screen.query_one(ListView).size.height > 0
        await pilot.press("escape")
        assert app.screen is picker and listing.highlighted_child.topic_id == target.id
        await pilot.press("left", "enter", "enter")
        await wait_for_editor(pilot)
        assert app.screen.exercise_id == app.manifest.exercises_for(middle.id)[0].id


async def test_one_track_preserves_highlight_and_shows_completion(workspace: Path):
    app = QiaomaApp(workspace)
    app.state.mark_done("strings01")
    async with app.run_test() as pilot:
        await pilot.press("f4", "down", "right")
        listing = app.screen.query_one(ListView)
        assert listing.highlighted_child.topic_id == "strings"
        row = " ".join(
            str(label.render()) for label in listing.highlighted_child.query(Label)
        )
        assert "✔" in row and "1/1" in row and "━" * 10 in row
        assert "文本处理入门" in str(app.screen.query_one("#preview", Label).render())


async def test_global_list_starts_on_current_exercise(workspace: Path):
    app = QiaomaApp(workspace)
    app.state.set_current("strings01")
    async with app.run_test() as pilot:
        await pilot.press("f3")
        assert (
            app.screen.query_one(ListView).highlighted_child.exercise_id == "strings01"
        )


def test_list_only_marks_unlocked_reviews(workspace: Path):
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    state.favorites.update({"variables01", "variables02"})
    state.mistakes.update({"variables01", "variables02"})
    free = format_exercise_line(state, manifest, manifest.exercise("variables01"))
    locked = format_exercise_line(state, manifest, manifest.exercise("variables02"))
    assert "★" in free and "错题" in free
    assert "🔒" in locked and "???" in locked
    assert "★" not in locked and "错题" not in locked and "年龄计算" not in locked


def _set_difficulties(app):
    app.manifest.exercises = [
        replace(ex, difficulty=level)
        for ex, level in zip(app.manifest.exercises, ("基础", "挑战", "进阶"))
    ]


async def test_f3_filter_hides_locked_and_skips_empty_selection(workspace):
    app = QiaomaApp(workspace)
    _set_difficulties(app)
    async with app.run_test(size=(48, 16)) as pilot:
        await pilot.press("f3")
        modal = app.screen
        listing = modal.query_one(ListView)
        assert "基础" in str(listing.highlighted_child.query_one(Label).render())
        locked = str(listing.children[1].query_one(Label).render())
        assert "挑战" not in locked and "年龄计算" not in locked and "???" in locked

        await pilot.press("shift+tab", "enter")
        assert app.screen is modal
        assert "暂无" in str(listing.children[0].query_one(Label).render())
        await pilot.press("tab", "tab")
        assert len(listing.children) == 1
        assert listing.highlighted_child.exercise_id == "variables01"
        await pilot.press("tab")
        assert len(listing.children) == 1
        assert listing.highlighted_child.exercise_id == "strings01"
        await pilot.press("enter")
        assert app.screen.exercise_id == "strings01"


async def test_filter_disabled_for_legacy_manifest(workspace):
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        await pilot.press("f3", "tab")
        assert len(app.screen.query_one(ListView).children) == 3
        assert not app.screen.query("#difficulty-tabs")


async def test_f4_sublist_keeps_locks_and_shows_difficulty(workspace):
    app = QiaomaApp(workspace)
    _set_difficulties(app)
    async with app.run_test(size=(48, 16)) as pilot:
        await pilot.press("f4", "enter", "tab")
        listing = app.screen.query_one(ListView)
        assert "基础" in str(listing.highlighted_child.query_one(Label).render())
        assert len(listing.children) == 2
        assert "挑战" not in str(listing.children[1].query_one(Label).render())


async def test_fifth_track_summary_and_filter_navigation(tmp_path):
    app = QiaomaApp(init_workspace(tmp_path / "all"))
    async with app.run_test(size=(48, 16)) as pilot:
        await pilot.press("f4", "left")
        listing = app.screen.query_one(ListView)
        assert listing.highlighted_child.topic_id == "practice"
        tracks = app.screen.query_one("#tracks", Label)
        assert "实战 0/13" in str(tracks.render())
        assert tracks.size.height <= 3 and listing.size.height >= 2
        await pilot.press("escape", "f3", "shift+tab")
        await pilot.pause()
        rows = app.screen.query_one(ListView).children
        ids = [row.exercise_id for row in rows]
        grades = next(row for row in rows if row.exercise_id == "grades01")
        assert grades.size.height >= 2  # 窄屏长标题可换行
        assert {"ledger01", "grades01", "organizer01"} <= set(ids)
        assert all(
            app.state.is_unlocked(app.manifest, app.manifest.exercise(id_))
            for id_ in ids
        )
