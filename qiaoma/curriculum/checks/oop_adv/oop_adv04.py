with _check_cases.case("示例卡号"):
    assert display == "**** **** **** 1234", "请保留末四位，其余数字需要隐藏。"

with _check_cases.case("末位有零"):
    assert str(UnionPay("1357000000000020")) == "**** **** **** 0020", "从当前对象的卡号取末四位，不能丢掉开头的零。"
