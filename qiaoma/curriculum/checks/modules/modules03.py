from datetime import date as _date

_check_cases(
    "days",
    [
        ("原假期", None, 212),
        ("同一天", {"end": _date(2026, 2, 1)}, 0),
        ("闰年二月", {"start": _date(2024, 2, 1), "end": _date(2024, 3, 1)}, 29),
    ],
    "用结束日期减去开始日期，从得到的时间差中读取天数。",
)
