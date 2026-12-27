with _check_cases.case("记录秒数"):
    assert isinstance(elapsed, (int, float)) and elapsed >= 0, "请把函数运行的秒数写入 elapsed。"

with _check_cases.case("等待时长变化"):
    for _seconds in (0.125, 0.75):
        _env = _check_cases.replay_clock(_seconds)
        assert abs(_env["elapsed"] - _seconds) < 1e-8, "用调用结束的时刻减去开始的时刻。"

with _check_cases.case("保留返回值"):
    assert timing(lambda: "返回")() == "返回", "装饰器还要返回原函数的运行结果。"
