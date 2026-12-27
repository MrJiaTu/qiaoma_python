import asyncio as _asyncio

with _check_cases.case("两个并发名额"):
    assert peak == 2 and active == 0, "处理时共享两个名额，结束后活跃数应归零。"

with _check_cases.case("只留一个名额"):
    sem = _asyncio.Semaphore(1)
    active = peak = 0
    _asyncio.run(main())
    assert peak == 1 and active == 0 and not sem.locked(), (
        "请在整个处理阶段使用同一个 sem，离开时释放名额。"
    )
