with _check_cases.case("满额与未满额"):
    assert p1 == 100 and p2 == 80, "价格达到门槛时才减去优惠金额。"

with _check_cases.case("正好达到门槛"):
    _small = make_coupon(50, 8)
    assert _small(50) == 42 and _small(49) == 49, "刚好达到门槛即可使用优惠券。"
    assert coupon(100) == 80, "创建新券不应改变已有的优惠规则。"

with _check_cases.case("同门槛不同面额"):
    _large = make_coupon(50, 30)
    assert _large(55) == 25 and _large(49) == 49, "门槛和面额分别由两个参数决定。"
