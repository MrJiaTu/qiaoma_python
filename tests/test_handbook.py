"""教材内容、示例输出及独立手册窗口。"""

import subprocess
import sys

import pytest
from rich.cells import cell_len
from textual.app import App
from textual.containers import VerticalScroll
from textual.widgets import Static

from qiaoma.core.handbook import format_lesson, handbook
from qiaoma.core.manifest import load_manifest
from qiaoma.core.workspace import packaged_curriculum
from qiaoma.screens.handbook import HandbookModal


def test_handbook_follows_packaged_course():
    topics = load_manifest(packaged_curriculum()).topics
    book = handbook()
    assert list(book) == [topic.id for topic in topics]
    assert len(book) == 32
    with pytest.raises(KeyError):
        format_lesson("custom")
    with pytest.raises(TypeError):
        book["custom"] = book["variables"]


@pytest.mark.parametrize("topic_id", handbook())
def test_lesson_has_runnable_example(topic_id):
    lesson = handbook()[topic_id]
    page = format_lesson(topic_id).plain
    for section in (
        lesson.topic.name,
        lesson.concept,
        lesson.explanation,
        lesson.code,
        lesson.pitfall,
        lesson.practice,
    ):
        assert section.strip() and section in page
    assert lesson.output.replace("\n", "\n      ") in page
    # 48 列终端扣去边框、内边距与滚动条，示例仍能保留原缩进。
    assert max(map(cell_len, lesson.code.splitlines())) <= 40

    # 仅在测试中执行随包教材，绝不从学员工作区读取示例。
    result = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", "-c", lesson.code],
        capture_output=True,
        encoding="utf-8",
        timeout=5,
        check=True,
    )
    assert result.stdout == lesson.output + "\n"


async def test_handbook_navigation_in_small_terminal():
    app = App()
    async with app.run_test(size=(48, 16)) as pilot:
        previous = app.screen
        app.push_screen(HandbookModal("generators"))
        await pilot.pause()
        frame = app.screen.query_one(VerticalScroll)
        body = frame.query_one(Static)
        assert "14 / 32" in str(frame.border_title)
        assert "迭代器与生成器" in str(body.render())
        assert frame.max_scroll_y > 0 and frame.max_scroll_x == 0
        await pilot.press("down")
        await pilot.pause()
        assert frame.scroll_y > 0
        await pilot.press("right")
        await pilot.pause()
        assert "15 / 32" in str(frame.border_title)
        assert "装饰器" in str(body.render())
        assert frame.scroll_y == 0
        await pilot.press("left", "escape")
        assert app.screen is previous


async def test_custom_topic_opens_first_page_and_wraps():
    app = App()
    async with app.run_test() as pilot:
        previous = app.screen
        app.push_screen(HandbookModal("custom"))
        await pilot.pause()
        frame = app.screen.query_one(VerticalScroll)
        assert "01 / 32" in str(frame.border_title)
        await pilot.press("left")
        assert "32 / 32" in str(frame.border_title)
        await pilot.press("right", "f10")
        assert app.screen is previous
