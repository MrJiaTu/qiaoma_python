import asyncio as _asyncio
import inspect as _inspect

with _check_cases.case("两批订单"):
    assert orders == ["A1", "A2", "B1"], "请收集所有批次的订单。"

with _check_cases.case("按批次产出"):
    async def _collect():
        return [batch async for batch in push_orders()]

    assert _inspect.isasyncgenfunction(push_orders), "请定义异步生成器。"
    assert _asyncio.run(_collect()) == [["A1", "A2"], ["B1"]], "保留批次，每次只交出一批。"

with _check_cases.case("增加批次"):
    async def _more():
        for _batch in (["新单"], [], ["甲", "乙"]):
            yield _batch

    push_orders = _more
    assert _asyncio.run(main()) == ["新单", "甲", "乙"], "用 async for 收集实际产出的各批订单。"
