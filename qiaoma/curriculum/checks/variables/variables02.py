_check_cases(
    "age",
    [
        ("入学登记", None, 23),
        ("不同出生年", {"birth_year": 2005}, 21),
        ("同年出生", {"current_year": 2020, "birth_year": 2020}, 0),
    ],
    "用当前年份减去出生年份，两个年份都要参与计算。",
    required_type=int,
)
