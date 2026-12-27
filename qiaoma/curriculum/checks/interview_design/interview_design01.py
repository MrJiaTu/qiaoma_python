with _check_cases.case("基础示例"):
    rl = RateLimiter(2)
    assert rl.allow(0) is True
    assert rl.allow(0) is True
    assert rl.allow(0) is False, "同一秒第三次应拒绝"
    assert rl.allow(1) is True, "新的一秒窗口应重置"
    assert rl.allow(1) is True
    assert rl.allow(1) is False

with _check_cases.case("不同限额与跨秒"):
    _one = RateLimiter(1)
    assert _one.allow(8) is True and _one.allow(8) is False
    assert _one.allow(14) is True and _one.allow(14) is False, "跨过数秒也要重置计数。"
