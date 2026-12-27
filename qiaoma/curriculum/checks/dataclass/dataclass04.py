with _check_cases.case("内容相同"):
    assert same is True and Order("米饭", 5) == Order("米饭", 5), (
        "两个不同的订单对象，内容完全相同时应相等。"
    )

with _check_cases.case("只改一个字段"):
    assert Order("米饭", 5) != Order("米饭", 6) and Order("饭", 5) != Order("面", 5), (
        "菜名或价格有一项不同，订单就不同。"
    )

with _check_cases.case("小数价格"):
    assert Order("米饭", 5.25) != Order("米饭", 5.5), "比较时不要丢失价格的小数部分。"
