with _check_cases.case("失败两次后成功"):
    assert result == "成功" and len(attempts) == 3, "第三次请求应成功。"

with _check_cases.case("超过上限"):
    _failed = []

    @retry(2)
    def _broken():
        _failed.append(1)
        raise ValueError(f"断开 {len(_failed)}")

    try:
        _broken()
    except ValueError as _exc:
        assert str(_exc) == "断开 2", "所有尝试都失败时应保留最后的异常。"
    else:
        raise AssertionError("超过次数仍未成功时需要重新抛出异常。")

    assert len(_failed) == 2, "次数参数表示最多尝试的总次数。"

with _check_cases.case("第四次才成功"):
    _tries = []

    @retry(4)
    def _slow():
        _tries.append(1)
        if len(_tries) < 4:
            raise RuntimeError("稍后再试")
        return 42

    assert _slow() == 42 and len(_tries) == 4, "重试次数由装饰器参数决定。"

with _check_cases.case("首次返回零"):
    _success = []
    assert retry(4)(lambda: _success.append(1) or 0)() == 0 and len(_success) == 1, (
        "函数正常返回后立即停止重试，返回 0 也算成功。"
    )
