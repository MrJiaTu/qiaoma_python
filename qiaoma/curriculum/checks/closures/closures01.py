from math import isclose as _isclose

with _check_cases.case("八折示例"):
    assert _isclose(sale, 80.0), "请用原价乘以传入的折扣率。"

with _check_cases.case("各自保留折扣"):
    _half = make_discount(0.5)
    _full = make_discount(1)
    assert _half(11) == 5.5 and _full(11) == 11 and _half(4) == 2, (
        "不同的折扣函数要分别记住自己的折扣率。"
    )

with _check_cases.case("零折扣率与小数价格"):
    assert make_discount(0)(19.9) == 0, "折扣率为 0 时，折后金额也为 0。"
    assert _isclose(make_discount(0.75)(19.8), 14.85), "小数价格也要按比例计算。"
