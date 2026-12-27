with _check_cases.case("下单后不可改号"):
    assert blocked is True and order.order_no == "DD001", "修改订单号应失败，且原单号要保持不变。"

with _check_cases.case("新订单的单号"):
    _new = Order("A", 1.5)
    assert _new.order_no == "A" and _new.amount == 1.5, "只读字段在创建时可以传入不同的值。"

with _check_cases.case("金额也只读"):
    _other = Order("B", 1.5)
    try:
        _other.amount = 2
    except AttributeError:
        pass
    else:
        raise AssertionError("金额字段也应只读。")
    assert _other.amount == 1.5, "尝试修改后应保留原金额。"
