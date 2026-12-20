_check_cases(
    "error",
    [
        ("原错误消息", None, "余额不足"),
        ("正常取款", (200, 60), 140),
        ("取完余额", (40, 40), 0),
    ],
    "只有取款金额超过余额时才抛出 ValueError，正常取款要返回剩余金额。",
    function="withdraw",
)

with _check_cases.case("差一元"):
    try:
        withdraw(12, 13)
    except ValueError as _error:
        assert str(_error) == "余额不足", "请把「余额不足」写入 ValueError 的消息。"
    else:
        raise AssertionError("余额不足时，打印或返回文本不会抛出 ValueError。")
