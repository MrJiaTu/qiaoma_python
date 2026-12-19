_check_cases(
    "balance",
    [
        ("普通消费", None, 37.5),
        ("不同余额", {"card_money": 75}, 62.5),
        ("刚好用完", {"card_money": 18, "noodle_price": 18}, 0),
        ("小数金额", {"noodle_price": 13.78}, 36.22),
    ],
    "请用 card_money 和 noodle_price 计算余额。换一张饭卡或换个面价，余额也要跟着变。",
)
