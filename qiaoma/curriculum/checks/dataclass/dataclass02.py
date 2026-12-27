with _check_cases.case("默认未支付"):
    assert order.dish == "麻辣烫" and order.delivery_fee == 3.0 and order.paid is False, (
        "只传菜名时，配送费默认 3 元，支付状态为 False。"
    )

with _check_cases.case("已付款的免配送订单"):
    _other = Order("面", delivery_fee=0.0, paid=True)
    assert (_other.dish, _other.delivery_fee) == ("面", 0.0) and _other.paid is True, (
        "不能用默认值覆盖明确传入的菜名、配送费或支付状态。"
    )

with _check_cases.case("仅指定配送费"):
    _custom = Order("馄饨", delivery_fee=4.5)
    assert _custom.delivery_fee == 4.5 and _custom.paid is False, "各字段的默认值分别生效。"
