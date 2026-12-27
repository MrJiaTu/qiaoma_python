import asyncio as _asyncio

with _check_cases.case("生产后消费"):
    assert taken == ["订单0", "订单1", "订单2"], "先放入订单，再按顺序收集消费结果。"

with _check_cases.case("更换订单"):
    async def _producer(q):
        assert isinstance(q, _asyncio.Queue), "请用异步队列传递订单。"
        await q.put("夜宵")
        await q.put("早餐")

    producer = _producer
    assert _asyncio.run(main()) == ["夜宵", "早餐"], "从生产者填入的队列中取出全部订单。"
