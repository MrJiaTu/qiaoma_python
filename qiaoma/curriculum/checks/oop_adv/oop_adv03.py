with _check_cases.case("两种支付方式"):
    assert r1 == "支付宝支付 10 元" and r2 == "微信支付 20 元", "两次结账应分别使用对应的支付方式。"

with _check_cases.case("新增支付方式"):
    class _Card:
        def pay(self, amount):
            return ("校园卡", amount)

    assert checkout(_Card(), 3.5) == ("校园卡", 3.5), "直接调用传入对象的 pay，保留返回值。"
