from math import isclose as _isclose

with _check_cases.case("默认配送费"):
    assert pay == 18.0, "别漏掉默认配送费。"

with _check_cases.case("免配送和自定金额"):
    assert Order("面", 5.25, 0).total() == 5.25, "免配送时只需支付菜价。"
    assert Order("饺子", 8, 1.5).total() == 9.5, "请使用本单的实际配送费。"

with _check_cases.case("配送费高于默认值"):
    _dinner = Order("豆腐", 11.8, 5.1)
    assert _isclose(_dinner.total(), 16.9) and _isclose(_dinner.total(), 16.9), (
        "配送费不一定低于 3 元，重复查询不能累加收费。"
    )
