_check_cases(
    "can_ship",
    [
        ("末件不合格", None, False),
        ("全部合格", {"results": [True, True]}, True),
        ("首件不合格", {"results": [False, True, True]}, False),
    ],
    "所有结果都为真才能放行，别漏掉首项或末项。",
)
