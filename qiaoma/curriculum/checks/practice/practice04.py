with _check_cases.case("达标边界"):
    assert best_streak([100, 80, 120, 100, 90], 100) == 2, (
        "跳绳 120 次和 100 次的两天连续达标。"
    )
    assert best_streak([3, 3, 3], 3) == 3, "刚好达到目标也算达标。"

with _check_cases.case("首尾连续区间"):
    assert best_streak([4, 5, 6, 2, 8], 4) == 3, "断开连续记录后，仍要保留此前的最长天数。"
    assert best_streak([7, 0, 9, 8, 7], 7) == 3, "最长的一段也可能持续到最后一天。"

with _check_cases.case("没有达标记录"):
    assert best_streak([1, 2, 0], 3) == 0, "没有一天达标，最长连续天数为 0。"
    assert best_streak([], 100) == 0, "没有记录时应返回 0。"
