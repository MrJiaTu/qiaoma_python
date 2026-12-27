with _check_cases.case("原支付凭证"):
    assert receipt == "支付宝支付 25.0 元", "核对金额两侧的空格与单位。"

with _check_cases.case("新的金额"):
    assert issubclass(Alipay, Payment) and Alipay().pay(7.25) == "支付宝支付 7.25 元", "请使用传给 pay 的实际金额。"
