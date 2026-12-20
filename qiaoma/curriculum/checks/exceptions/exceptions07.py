_check_cases(
    "caught",
    [
        ("异常已捕获", None, "余额不足"),
        ("付款成功", (30, 7), 23),
        ("刚好付清", (7, 7), 0),
    ],
    "余额不足才抛异常，付款成功后请返回余额。",
    function="pay",
)

with _check_cases.case("自定义异常"):
    assert (
        issubclass(InsufficientBalanceError, Exception)
        and InsufficientBalanceError.__name__ == "InsufficientBalanceError"
    ), "请创建自己的 InsufficientBalanceError 异常类。"
    try:
        pay(5, 6)
    except InsufficientBalanceError:
        pass
    else:
        raise AssertionError("余额不足时应该由 pay 抛出 InsufficientBalanceError。")
