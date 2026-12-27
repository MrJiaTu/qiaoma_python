import asyncio as _asyncio

with _check_cases.case("放餐后锁箱"):
    assert events == ["开箱", "放餐", "锁箱"], "离开异步上下文时要自动锁箱。"


async def _again(interrupt):
    events.clear()
    try:
        async with DeliveryBox():
            assert events == ["开箱"], "进入异步上下文时应先开箱。"
            if interrupt:
                raise RuntimeError("放餐中断")
    except RuntimeError:
        if not interrupt:
            raise
    assert events == ["开箱", "锁箱"], "即使没有放餐或发生异常，退出时也要锁箱。"


with _check_cases.case("没有放餐"):
    _asyncio.run(_again(False))

with _check_cases.case("放餐中断"):
    _asyncio.run(_again(True))
