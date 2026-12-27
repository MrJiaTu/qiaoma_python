import asyncio as _asyncio

with _check_cases.case("接单后上菜"):
    assert events == ["接单", "菜好了"], "菜做好前，前台应能接单。"


async def _test():
    _started = _asyncio.Event()
    _ordered = _asyncio.Event()

    async def _cook():
        _started.set()
        await _ordered.wait()
        await _asyncio.sleep(0)
        events.append("上菜")

    async def _take():
        await _started.wait()
        _ordered.set()
        events.append("记单")

    global cook, take_order
    cook, take_order = _cook, _take
    events.clear()
    try:
        await _asyncio.wait_for(main(), timeout=1)
    except _asyncio.TimeoutError:
        raise AssertionError("两个任务应同时推进，请先创建后台任务，再接单。") from None
    assert events == ["记单", "上菜"], "接单后还需等待做菜任务完成。"


with _check_cases.case("同时进行并等到结束"):
    _asyncio.run(_test())
