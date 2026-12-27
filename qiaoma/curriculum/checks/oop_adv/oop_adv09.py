with _check_cases.case("示例手续费"):
    assert abs(fee - 8.0) < 1e-9, "需要加上基类手续费和信用卡附加费。"

with _check_cases.case("父类费率调整"):
    from unittest.mock import patch as _patch

    with _patch.object(Payment, "fee", lambda self, amount: 3.0):
        assert abs(CreditCard().fee(250) - 3.5) < 1e-9, "请复用父类的 fee，并按本次金额计算附加费。"
