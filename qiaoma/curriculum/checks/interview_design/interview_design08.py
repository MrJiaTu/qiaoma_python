with _check_cases.case("基础示例"):
    assert retry_delays(3, 5) == [1, 2, 4]
    assert retry_delays(10, 3) == [1, 2, 4]
    assert retry_delays(0, 3) == []

with _check_cases.case("不重试与更长退避"):
    assert retry_delays(3, 0) == [], "重试次数为零时不等待。"
    assert retry_delays(5, 5) == [1, 2, 4, 8, 16]
