with _check_cases.case("余额较多"):
    assert rich is True and (Wallet(3) > Wallet(0)) is True, "余额较多时应返回 True。"

with _check_cases.case("余额较少"):
    assert (Wallet(2) > Wallet(3)) is False, "比较两个对象自己的余额。"

with _check_cases.case("余额相等"):
    assert (Wallet(9) > Wallet(9)) is False, "余额相同时不满足严格大于。"
