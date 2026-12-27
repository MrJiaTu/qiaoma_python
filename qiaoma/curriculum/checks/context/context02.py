with _check_cases.case("发生异常也落锁"):
    assert events == ["开锁", "落锁"], "离开 with 时别忘了落锁。"

with _check_cases.case("正常结束也落锁"):
    events.clear()
    with BikeLock():
        events.append("还车")
    assert events == ["开锁", "还车", "落锁"], "正常还车时也要落锁。"

with _check_cases.case("保留原异常"):
    for _fault in (ValueError("摔车了"), RuntimeError("故障")):
        events.clear()
        try:
            with BikeLock():
                raise _fault
        except Exception as _error:
            assert _error is _fault, "落锁后请保留原始异常，不要抛出其他异常。"
        else:
            raise AssertionError("请把原异常交给 with 外层处理。")
        assert events == ["开锁", "落锁"], "不同异常都应触发落锁。"
