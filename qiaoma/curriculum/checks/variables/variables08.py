_check_cases(
    "total",
    [
        ("三件商品", None, 22.0),
        ("促销改价", {"price_1": "1.75", "price_2": "3.80", "price_3": "7.50"}, 13.05),
        ("赠品免单", {"price_2": "0.00"}, 16.0),
    ],
    "收银系统读到的是三段文本，请分别转成 float 再求和。",
    required_type=float,
)
