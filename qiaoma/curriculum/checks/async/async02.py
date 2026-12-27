import asyncio as _asyncio

with _check_cases.case("取餐结果"):
    assert result == "黄焖鸡", "要等待 cook 返回菜名，不能直接交出协程对象。"

with _check_cases.case("换一道菜"):
    _cooked = []

    async def _new_meal():
        await _asyncio.sleep(0)
        _cooked.append("馄饨")
        return _cooked[-1]

    cook = _new_meal
    assert _asyncio.run(fetch_meal()) == "馄饨" and len(_cooked) == 1, (
        "每次取餐只需等一份菜做好，再返回实际取得的菜品。"
    )
