_check_cases(
    "sale",
    [
        ("整百原价", None, 80),
        ("零钱折扣", (23.5,), 18.8),
        ("免费商品", (0,), 0),
    ],
    "传入不同原价时，eight_off 都要返回原价的 80%。",
    function="eight_off",
)
