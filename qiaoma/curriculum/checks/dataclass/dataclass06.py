with _check_cases.case("分别创建默认列表"):
    from dataclasses import is_dataclass as _is_dataclass

    assert _is_dataclass(Order), "请保留 Order 的 dataclass 定义。"
    _order2 = Order("盖饭")
    order.coupons.append("满减券")
    assert _order2.coupons == [], "不同订单不能共享同一个列表。"

with _check_cases.case("自带优惠券"):
    assert Order("米饭", coupons=["折扣券"]).coupons == ["折扣券"], "显式传入优惠券时要保留。"
