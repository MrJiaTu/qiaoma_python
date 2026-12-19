def _new_default(dish, count=2, note="无"):
    return f"{dish}x{count} 备注:{note}"


_check_cases(
    "order",
    [
        ("微辣黄焖鸡", None, "黄焖鸡x1 备注:微辣"),
        ("默认份数变化", {"place_order": _new_default}, "黄焖鸡x2 备注:微辣"),
        ("省略备注", ("宫保鸡丁",), "宫保鸡丁x1 备注:无"),
        ("指定份数", ("炒饭", 3), "炒饭x3 备注:无"),
    ],
    "调用 place_order 时只传菜名和 note 关键字参数，让 count 使用默认值。请将返回值赋给 order。",
    function="place_order",
)
