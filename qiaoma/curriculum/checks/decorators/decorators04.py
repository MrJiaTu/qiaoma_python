with _check_cases.case("首次和第二次"):
    assert r1 == r2 == "已提交", "前两次抢票都应正常执行。"

with _check_cases.case("超过上限"):
    assert r3 == "系统繁忙" and all(grab() == "系统繁忙" for _ in range(4)), (
        "从第三次开始应一直拦截，不能自动重置限制。"
    )

with _check_cases.case("不同接口独立限流"):
    _calls = []
    _other = limit(lambda: _calls.append(1) or "OK")
    assert [_other() for _ in range(4)] == ["OK", "OK", "系统繁忙", "系统繁忙"], (
        "每个被装饰的函数应有自己的计数。"
    )
    assert len(_calls) == 2, "超出上限后不要再执行原函数。"
