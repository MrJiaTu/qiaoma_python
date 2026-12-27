with _check_cases.case("下单前写日志"):
    assert calls == ["开始处理", "下单"], "先写日志，再调用原函数。"

with _check_cases.case("装饰时不执行"):
    calls.clear()
    _pay = log(lambda: calls.append("付款"))
    assert callable(_pay) and not calls, "装饰时只返回包装函数，等调用时再写日志、付款。"

with _check_cases.case("多次调用"):
    calls.clear()
    _pay = log(lambda: calls.append("付款"))
    _pay()
    _pay()
    assert calls == ["开始处理", "付款"] * 2, "每次调用都要先记录开始，再调用传入的函数。"
