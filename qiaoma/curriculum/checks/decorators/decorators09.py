with _check_cases.case("下单顺序"):
    assert steps == ["auth", "log", "order"], "顺序应为权限检查、日志、下单。"

with _check_cases.case("再次调用"):
    steps.clear()
    order()
    assert steps == ["auth", "log", "order"], "每次调用时都应依次通过两层装饰器。"

with _check_cases.case("实际经过两层包装"):
    _events = []

    def _watch(label):
        def _decorate(fn):
            def _call(*args, **kwargs):
                _events.append(label)
                return fn(*args, **kwargs)
            return _call
        return _decorate

    _check_cases.replay({"auth": _watch("检查"), "log": _watch("日志")})
    assert _events == ["检查", "日志"], "请调整 auth 和 log 的包装顺序，不要手工拼接步骤。"
