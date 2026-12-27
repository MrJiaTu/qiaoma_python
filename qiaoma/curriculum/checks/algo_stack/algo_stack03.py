with _check_cases.case("升温与连续降温"):
    assert daily_temperatures([73, 74, 75, 71, 69, 72, 76, 73]) == [1, 1, 4, 2, 1, 1, 0, 0]
    assert daily_temperatures([30, 20, 10]) == [0, 0, 0]

with _check_cases.case("同温不算更暖"):
    assert daily_temperatures([30, 30, 31, 31]) == [2, 1, 0, 0], "温度必须严格升高。"
    assert daily_temperatures([]) == []
