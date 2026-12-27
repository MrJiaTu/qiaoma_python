import asyncio as _asyncio

with _check_cases.case("送达与收尾"):
    assert results == ["骑手A已送达", "骑手B已送达"], "按提交顺序收集两位骑手的结果。"
    assert active == 0, "送达后在途人数应清零。"

with _check_cases.case("在途峰值"):
    assert peak == 2, "两位骑手要同时在途。"

async def _trial():
    _a_started, _b_done = _asyncio.Event(), _asyncio.Event()
    _starts = []

    async def _delivery(name):
        _starts.append(name)
        if name == "骑手A":
            _a_started.set()
            await _b_done.wait()
        else:
            await _a_started.wait()
            _b_done.set()
        return name + "已签收"

    global deliver
    deliver = _delivery
    try:
        _result = await _asyncio.wait_for(main(), timeout=1)
    except _asyncio.TimeoutError:
        raise AssertionError("等第一单送达才安排下一单还是串行。请同时派出两单。") from None
    assert sorted(_starts) == ["骑手A", "骑手B"], "分别派给两位骑手，每单只派一次。"
    assert _result == ["骑手A已签收", "骑手B已签收"], "不论送达次序，都按提交顺序收集实际返回值。"


with _check_cases.case("骑手 B 先送达"):
    _asyncio.run(_trial())
