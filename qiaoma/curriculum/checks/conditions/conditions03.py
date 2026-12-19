_check_cases(
    "is_leap",
    [
        ("普通闰年", None, True),
        ("普通平年", {"year": 2023}, False),
        ("整百平年", {"year": 1900}, False),
        ("整百闰年", {"year": 2000}, True),
    ],
    "先检查能否被 4 整除。整百年份还需要能被 400 整除才是闰年。",
)
