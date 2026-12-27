with _check_cases.case("正常开工收工"):
    assert events == ["开工", "干活", "收工"], "yield 前后分别记录开工和收工。"

with _check_cases.case("意外中断时收工"):
    events.clear()
    _fault = ValueError("中断")
    try:
        with work_session():
            assert events == ["开工"], "进入会话时应先开工。"
            raise _fault
    except ValueError as _error:
        assert _error is _fault, "请让外层拿到原异常，不要重新生成另一个异常。"
    else:
        raise AssertionError("收工后应继续向外传递异常。")
    assert events == ["开工", "收工"], "会话意外中断也要收工。"
