from datetime import date as _date

_check_cases(
    "weekday",
    [
        ("国庆节", None, 3),
        ("周一", {"national_day": _date(2026, 10, 5)}, 0),
        ("周日", {"national_day": _date(2026, 10, 4)}, 6),
    ],
    "要取得星期编号而非月份中的日期，weekday() 的周一从 0 开始。",
)
