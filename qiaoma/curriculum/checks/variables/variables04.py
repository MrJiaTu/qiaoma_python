_check_cases(
    "height_m",
    [
        ("体检身高", None, 1.65),
        ("整米身高", {"height_cm": 100}, 1.0),
        ("不足一米", {"height_cm": 93}, 0.93),
    ],
    "一米有 100 厘米。换算时记得保留小数部分。",
    required_type=float,
)
