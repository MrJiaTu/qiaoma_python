with _check_cases.case("开锁后骑行"):
    assert events == ["开锁", "骑行", "落锁"], "骑行结束后要自动落锁。"

with _check_cases.case("没有骑行"):
    events.clear()
    with BikeLock():
        assert events == ["开锁"], "进入 with 时先开锁。"
    assert events == ["开锁", "落锁"], "即便没有骑行，退出时也要落锁。"

with _check_cases.case("骑行中断"):
    events.clear()
    try:
        with BikeLock():
            raise RuntimeError("中止")
    except RuntimeError:
        pass
    assert events == ["开锁", "落锁"], "不论用车是否顺利，离开 with 都要落锁。"
