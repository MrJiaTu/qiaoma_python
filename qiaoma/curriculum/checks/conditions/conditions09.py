_check_cases(
    "strength",
    [
        ("刚满八位", None, "强"),
        ("有数字但短", {"password": "abc1234"}, "弱"),
        ("足长无数字", {"password": "abcdefgh"}, "弱"),
        ("首位数字", {"password": "1abcdefgh"}, "强"),
    ],
    "长度至少 8 位和包含数字这两个条件必须同时成立，数字可以出现在任何位置。",
)
