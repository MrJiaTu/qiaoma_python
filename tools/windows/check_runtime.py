"""由解压后的解释器执行。在原生 Windows 上验证真实欢迎界面和整套判题。"""

import asyncio
import ctypes
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from textual import events
from textual.widgets import Input, Static

import qiaoma
from qiaoma.app import QiaomaApp
from qiaoma.core.display import PLAIN
from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import packaged_curriculum
from qiaoma.screens.welcome import WelcomeModal
from qiaoma.widgets import ime


async def check_input() -> None:
    """验证打包后可加载系统编辑框，并在兼容模式下测试中文上屏和撤销。"""
    if (
        not ime.WINDOWS
        or not ime._dialog_template()
        or not ctypes.windll.user32.DialogBoxIndirectParamW
    ):
        raise RuntimeError("免安装版无法加载 Windows 中文输入组件")
    token = PLAIN.set(True)
    try:
        app = QiaomaApp(Path.home() / ".qiaoma")
        async with app.run_test(size=(40, 16)) as pilot:
            # 窄屏首帧会把光标移到题目说明。等定位结束再选定插入位置。
            await pilot.pause()
            editor = app.screen.editor
            if editor.styles.border.top[0] != "ascii":
                raise RuntimeError("字体兼容边框未启用")
            source = editor.text
            editor.move_cursor((0, 0))
            app.post_message(events.Key("ideographic_space", "\u3000"))
            await pilot.pause()
            if editor.cursor_location != (0, 1) or editor.text != "\u3000" + source:
                raise RuntimeError("未能保留全角空格")
            await pilot.press("ctrl+z", "ctrl+o", "ctrl+o")
            if not editor.has_focus or editor.text != source:
                raise RuntimeError("撤销或按键帮助返回后内容异常")
    finally:
        PLAIN.reset(token)
    print("Windows 中文输入组件、字体兼容模式、全角空格和撤销检查通过。")


async def capture(path: Path) -> None:
    app = QiaomaApp(Path.home() / ".qiaoma", show_plan=True, show_welcome=True)
    async with app.run_test(size=(90, 26)) as pilot:
        await pilot.pause()
        if not isinstance(app.screen, WelcomeModal):
            raise TypeError("Welcome screen missing")
        screenshot = app.export_screenshot(title="敲码 · qiaoma", simplify=True)
        with path.open("x", encoding="utf-8") as stream:
            stream.write(screenshot)
        await pilot.press("enter", "*", "f12", "enter")
        if isinstance(app.screen, WelcomeModal):
            raise TypeError("Cannot finish the welcome exercise")
        await pilot.resize_terminal(40, 16)
        await pilot.press("f11")
        if not app.screen.query("#key-guide"):
            raise TypeError("Keyboard guide missing")
        await pilot.press("escape", "ctrl+g", "f8")
        if app.screen.exercise_id != "variables01":
            raise TypeError("Cannot resume the first exercise")
        editor = app.screen
        await pilot.resize_terminal(32, 16)
        await pilot.press("ctrl+b")
        archive = Path.home() / "界面 备份.zip"
        app.screen.query_one(Input).value = str(archive)
        await pilot.press("enter")
        await app.workers.wait_for_complete()
        await pilot.pause()
        if not archive.is_file() or "已备份" not in str(
            app.screen.query_one("#archive-message", Static).render()
        ):
            raise RuntimeError("免安装版无法从编辑器备份")
        await pilot.press("f3", "enter")
        await app.workers.wait_for_complete()
        await pilot.pause()
        if "校验通过" not in str(
            app.screen.query_one("#archive-message", Static).render()
        ):
            raise RuntimeError("免安装版无法预览新建的备份")
        restored = Path.home() / "界面 恢复"
        app.screen.query_one(Input).value = str(restored)
        await pilot.press("enter")
        if restored.exists():
            raise RuntimeError("未按 F6 时已恢复备份")
        await pilot.press("f6")
        await app.workers.wait_for_complete()
        await pilot.pause()
        await pilot.press("escape")
        if app.screen is not editor or not editor.editor.has_focus:
            raise RuntimeError("恢复完成后无法返回原编辑器")
        for name in ("info.toml", "exercises/variables/variables01.py"):
            if (restored / name).read_bytes() != (app.workspace / name).read_bytes():
                raise RuntimeError(f"界面恢复时原始文件发生变化 {name}")
        print("32×16 编辑器备份、预览、确认恢复和返回均通过。")


def check(exercise) -> None:
    result = run_check(
        packaged_curriculum(), exercise, timeout=20, draft=reference_code(exercise)
    )
    if (
        not result.passed
        or not result.cases
        or not all(case.passed for case in result.cases)
    ):
        raise RuntimeError(f"{exercise.id}: {result.message}")


if __name__ == "__main__":
    runtime = Path(sys.executable).resolve().parent
    if not Path(qiaoma.__file__).resolve().is_relative_to(runtime):
        raise RuntimeError(f"Unexpected package location: {qiaoma.__file__}")
    if not sys.flags.isolated or any(
        not Path(entry).resolve().is_relative_to(runtime) for entry in sys.path
    ):
        raise RuntimeError("免安装版加载了运行目录以外的 Python 路径")
    asyncio.run(capture(Path(sys.argv[1])))
    asyncio.run(check_input())
    course = load_manifest(packaged_curriculum())
    if len(course.exercises) != 293:
        raise RuntimeError("免安装包题目数量异常")
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(check, course.exercises))
    print(f"Passed all {len(course.exercises)} bundled solutions.")
