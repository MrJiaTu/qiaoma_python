_check_cases(
    "fee",
    [
        ("两公斤快递", None, 14),
        ("零重量", (0,), 8),
        ("半公斤快递", (0.5,), 9.5),
    ],
    "让 shipping_fee 根据传入的重量计算并返回运费。即使重量为零，也收 8 元基础运费。",
    function="shipping_fee",
)
