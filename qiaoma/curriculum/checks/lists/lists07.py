_check_cases(
    "has_coupon",
    [
        ("首张满减券", None, True),
        ("没有满减券", {"coupons": ["运费券", "会员折扣"]}, False),
        ("末张满减券", {"coupons": ["运费券", "满减券"]}, True),
    ],
    "在整个卡包中查找完整的“满减券”，结果应为布尔值。",
)
