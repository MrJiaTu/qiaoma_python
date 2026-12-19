_check_cases(
    "order_count",
    [
        ("从零接单", None, 2),
        ("已有订单", {"order_count": 7}, 9),
        ("跨过十单", {"order_count": 9}, 11),
    ],
    "每次接单要更新同一个全局 order_count，请在已有单量上加一。",
)

# 验证真正更新计数的是接单函数，排除在函数外直接给计数加二的写法。
_previous = order_count
receive_order()
assert order_count == _previous + 1, "再次调用 receive_order 也要让全局计数加一。"
