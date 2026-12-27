with _check_cases.case("退出后可查"):
    assert getattr(t, "elapsed", -1) >= 0, "在离开 with 块时记录 elapsed。"

with _check_cases.case("测量不同耗时"):
    for _seconds in (0.125, 0.75):
        _env = _check_cases.replay_clock(_seconds)
        assert abs(_env["t"].elapsed - _seconds) < 1e-8, "进入时记录开始时刻，退出时计算差值，单位为秒。"
