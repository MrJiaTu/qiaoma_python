with _check_cases.case("拒绝负数"):
    assert caught is True, "创建负金额订单应抛出 ValueError。"
    try:
        Order(-0.01)
    except ValueError:
        pass
    else:
        raise AssertionError("金额小于 0 就应拒绝，包括负小数。")

with _check_cases.case("零金额和整数"):
    assert Order(0).amount == 0 and Order(10).amount == 10, "零金额和正数均合法。"

with _check_cases.case("保留正小数"):
    try:
        _small = Order(0.25)
    except ValueError as _error:
        raise AssertionError("正的小数金额也允许下单。") from _error
    assert _small.amount == 0.25, "不要截断合法的小数金额。"
