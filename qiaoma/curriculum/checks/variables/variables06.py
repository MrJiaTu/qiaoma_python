_check_cases(
    "is_open",
    [
        ("午餐时间", None, True),
        ("尚未开门", {"hour": 9}, False),
        ("刚好开门", {"hour": 10}, True),
        ("刚好关门", {"hour": 19}, False),
    ],
    "营业时间包含 10 点，不包含 19 点。两个条件要同时满足。",
)
