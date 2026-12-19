_check_cases(
    "each",
    [
        ("宿舍聚餐", None, 62.5),
        ("两人平摊", (81, 2), 40.5),
        ("一人结账", (27, 1), 27),
    ],
    "让 split_bill 用账单总额除以实际人数，保留小数部分。",
    function="split_bill",
)
