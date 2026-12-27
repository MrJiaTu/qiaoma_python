import asyncio as _asyncio

with _check_cases.case("面馆先完成"):
    assert order == ["面馆", "快餐店"], "谁先完成谁在前面，不按提交顺序收集。"


async def _trial():
    _ready = _asyncio.Event()
    _started = []

    async def _make(name, delay):
        _started.append(name)
        if len(_started) == 2:
            _ready.set()
        await _ready.wait()
        if name == "面馆":
            await _asyncio.sleep(0)
            await _asyncio.sleep(0)
        return name + "完成"

    global make
    make = _make
    try:
        return await _asyncio.wait_for(main(), timeout=1)
    except _asyncio.TimeoutError:
        raise AssertionError("请把两家餐厅的任务都交出去，再按完成顺序收集。") from None


with _check_cases.case("快餐店先完成"):
    assert _asyncio.run(_trial()) == ["快餐店完成", "面馆完成"], (
        "完成顺序改变时也要先收集最早完成的任务，并使用实际返回值。"
    )
