import asyncio as _asyncio

with _check_cases.case("超时改派"):
    assert result == "超时改派", "请为慢配送设置等待上限，并处理超时。"

with _check_cases.case("提前送达"):
    async def _quick():
        return "提前到达"

    slow_deliver = _quick
    assert _asyncio.run(main()) == "提前到达", "没有超时时应返回配送协程的实际结果。"
