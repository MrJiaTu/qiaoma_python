"""共享测试夹具：在临时目录中构造一个迷你课程工作区。"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import pytest

MINI_INFO_TOML = """\
[[topics]]
id = "variables"
name = "变量与类型"
track = "初级"
description = "从饭卡找零开始认识变量"

[[topics]]
id = "strings"
name = "字符串"
track = "初级"
description = "文本处理入门"

[[exercises]]
id = "variables01"
topic = "variables"
title = "饭卡找零"
hints = ["先算出总价", "再用减法求找零"]

[[exercises]]
id = "variables02"
topic = "variables"
title = "年龄计算"
hints = ["用当前年份减去出生年份"]

[[exercises]]
id = "strings01"
topic = "strings"
title = "打招呼"
hints = ["用加号拼接字符串"]
"""

PASSING_EXERCISE = """\
change = 100 - 35
"""

PASSING_CHECK = """\
assert change == 65, "找零应为 65 元"
"""

BLOCKED_EXERCISE = """\
# 我还没做完
change = 100 - 35
"""

FAILING_CHECK = """\
assert change == 999, "故意失败的检查"
"""


def make_workspace(root: Path) -> Path:
    """在 root 下构造一个包含两门课题的迷你工作区。"""
    ws = root / "workspace"
    (ws / "exercises" / "variables").mkdir(parents=True)
    (ws / "exercises" / "strings").mkdir(parents=True)
    (ws / "checks" / "variables").mkdir(parents=True)
    (ws / "checks" / "strings").mkdir(parents=True)

    (ws / "info.toml").write_text(MINI_INFO_TOML, encoding="utf-8")
    (ws / "exercises" / "variables" / "variables01.py").write_text(
        PASSING_EXERCISE, encoding="utf-8"
    )
    (ws / "exercises" / "variables" / "variables02.py").write_text(
        BLOCKED_EXERCISE, encoding="utf-8"
    )
    (ws / "exercises" / "strings" / "strings01.py").write_text(
        PASSING_EXERCISE, encoding="utf-8"
    )
    (ws / "checks" / "variables" / "variables01.py").write_text(
        PASSING_CHECK, encoding="utf-8"
    )
    (ws / "checks" / "variables" / "variables02.py").write_text(
        PASSING_CHECK, encoding="utf-8"
    )
    (ws / "checks" / "strings" / "strings01.py").write_text(
        FAILING_CHECK, encoding="utf-8"
    )
    return ws


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    return make_workspace(tmp_path)


@pytest.fixture
def wait_for_editor():
    """列表、课程地图分别异步关闭，等待编辑器处理完选题结果。"""
    from qiaoma.screens.exercise import ExerciseScreen

    async def wait(pilot):
        async def return_to_editor():
            while not isinstance(pilot.app.screen, ExerciseScreen):
                await pilot.pause(0.01)
            await pilot.pause()

        await asyncio.wait_for(return_to_editor(), timeout=5)

    return wait


@pytest.fixture(autouse=True)
def finish_windows_timers(request):
    """旧版 pytest-asyncio 直接关闭 event_loop，Windows 的计时器取消仍要等线程返回。"""
    if os.name != "nt" or "event_loop" not in request.fixturenames:
        yield
        return
    loop = request.getfixturevalue("event_loop")
    yield
    if not loop.is_closed() and (pending := asyncio.all_tasks(loop)):
        # 正常退出时 asyncio.run 会完成收尾。这里等待实际结束，不吞掉未停止的任务。
        _, remaining = loop.run_until_complete(asyncio.wait(pending, timeout=2))
        assert not remaining, f"界面退出后仍有任务在运行 {remaining}"


@pytest.fixture
def directory_link():
    """Windows 目录联接无需符号链接特权，其他系统验证目录符号链接。"""

    def make_link(link: Path, target: Path):
        if os.name == "nt":
            import _winapi

            try:
                _winapi.CreateJunction(str(target), str(link))
            except PermissionError:
                pytest.skip("当前 Windows 进程没有创建目录联接的权限")
        else:
            link.symlink_to(target, target_is_directory=True)
        assert link.resolve() == target.resolve()

    return make_link
