with _check_cases.case("分秒格式"):
    assert play_time(187) == "3:07", "187 秒是 3 分 7 秒，秒数不足两位时要补零。"
    assert play_time(0) == "0:00", "零秒也应返回完整的分钟和秒数字符串。"

with _check_cases.case("一分钟的边界"):
    assert play_time(59) == "0:59", "不足一分钟时，分钟部分应为 0。"
    assert play_time(60) == "1:00", "整分钟的秒数应显示为 00。"

with _check_cases.case("累计分钟"):
    assert play_time(3661) == "61:01", "满一小时后仍要累计分钟，不要切换成小时。"
    assert play_time(7510) == "125:10", "分钟允许超过两位，秒数达到两位时不用补零。"
