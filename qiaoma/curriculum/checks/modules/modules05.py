_check_cases(
    "boxes",
    [
        ("多出一件", None, 5),
        ("刚好装满", {"items": 24, "per_box": 8}, 3),
        ("不到一箱", {"items": 1, "per_box": 10}, 1),
        ("无需发货", {"items": 0}, 0),
    ],
    "请根据实际容量计算箱数，只有在装不下时才多加一箱。试试 math.ceil。",
)
