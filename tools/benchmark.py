"""在独立临时工作区重复测量 CLI、新进程 TUI 首屏和选题开销。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from qiaoma.core.manifest import load_manifest
from qiaoma.core.plan import next_item
from qiaoma.core.state import State
from qiaoma.core.workspace import init_workspace

_FIRST_SCREEN = """
import asyncio, sys
from pathlib import Path
from time import perf_counter
start = perf_counter()
from qiaoma.app import QiaomaApp
from qiaoma.screens.plan import PlanModal
async def main():
    app = QiaomaApp(Path(sys.argv[1]), show_plan=True)
    async with app.run_test(size=(80, 24)) as pilot:
        await pilot.pause()
        assert isinstance(app.screen, PlanModal)
        print(perf_counter() - start)
asyncio.run(main())
"""


def measure(root: Path, runs: int) -> dict[str, float]:
    ws = init_workspace(root / "临时 学习目录")
    course = load_manifest(ws)
    state = State.load(ws)

    def fresh(*args: str) -> bytes:
        return subprocess.check_output(
            [sys.executable, "-I", "-X", "utf8", *args],
            cwd=root,
            stdin=subprocess.DEVNULL,
            timeout=30,
        )

    def cli(*args: str) -> float:
        start = perf_counter()
        fresh("-m", "qiaoma", "-w", str(ws), *args)
        return perf_counter() - start

    def plan() -> float:
        start = perf_counter()
        for _ in range(100):
            next_item(state, course)
        return (perf_counter() - start) / 100

    def first_screen() -> float:
        return float(fresh("-c", _FIRST_SCREEN, str(ws)).strip())

    def reinit() -> float:
        start = perf_counter()
        init_workspace(ws)
        return perf_counter() - start

    samples = {
        "version": lambda: cli("--version"),
        "next": lambda: cli("next"),
        "plan": lambda: cli("plan"),
        "tui_plan": first_screen,
        "next_item": plan,
        "reinit": reinit,
    }
    timings: dict[str, list[float]] = {key: [] for key in samples}
    for _ in range(runs + 1):
        for key, action in samples.items():
            timings[key].append(action())
    return {k: round(median(v[1:]) * 1000, 3) for k, v in timings.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=7, help="预热一次后取中位数")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("至少测量一次")
    with TemporaryDirectory(prefix="qiaoma-bench-") as folder:
        result = measure(Path(folder), args.runs)
    print(json.dumps({"runs": args.runs, "median_ms": result}, indent=2))
