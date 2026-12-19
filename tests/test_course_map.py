"""课程地图的轨道导航、进度与题目状态。"""

from pathlib import Path

from textual.widgets import Label, ListView

from qiaoma.app import QiaomaApp
from qiaoma.core.manifest import load_manifest
from qiaoma.core.state import State
from qiaoma.core.workspace import init_workspace
from qiaoma.screens.exlist import ExerciseListModal, format_exercise_line
from qiaoma.screens.picker import TopicPickerScreen


async def test_map_tracks_focus_and_drill_down(tmp_path: Path):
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
