"""由解压后的解释器执行。在原生 Windows 上验证真实欢迎界面和整套判题。"""

import asyncio
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import qiaoma
from qiaoma.app import QiaomaApp
from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import packaged_curriculum
from qiaoma.screens.welcome import WelcomeModal


async def capture(path: Path) -> None:
    app = QiaomaApp(Path.home() / ".qiaoma", show_plan=True, show_welcome=True)
    async with app.run_test(size=(90, 26)) as pilot:
        await pilot.pause()
        if not isinstance(app.screen, WelcomeModal):
            raise TypeError("Welcome screen missing")
        path.write_text(
            app.export_screenshot(title="敲码 · qiaoma", simplify=True),
            encoding="utf-8",
        )
        await pilot.press("enter", "*", "f12", "enter")
        if isinstance(app.screen, WelcomeModal):
            raise TypeError("Cannot finish the welcome exercise")


def check(exercise) -> None:
    result = run_check(
        packaged_curriculum(), exercise, timeout=20, draft=reference_code(exercise)
    )
    if not result.passed:
        raise RuntimeError(f"{exercise.id}: {result.message}")


if __name__ == "__main__":
    runtime = Path(sys.executable).resolve().parent
    if not Path(qiaoma.__file__).resolve().is_relative_to(runtime):
        raise RuntimeError(f"Unexpected package location: {qiaoma.__file__}")
    asyncio.run(capture(Path(sys.argv[1])))
    course = load_manifest(packaged_curriculum())
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(check, course.exercises))
    print(f"Passed all {len(course.exercises)} bundled solutions.")
