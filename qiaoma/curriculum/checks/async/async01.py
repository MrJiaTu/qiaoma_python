import inspect as _inspect

with _check_cases.case("运行问候协程"):
    assert _inspect.iscoroutinefunction(greet), "保留 greet 的协程定义。"
    assert result == "你好，外卖平台", "请执行协程，result 应是返回的文字。"

with _check_cases.case("问候内容变化"):
    _greetings = []

    async def _another_greeting():
        _greetings.append("欢迎新同学")
        return _greetings[-1]

    _trial = _check_cases.replay({"greet": _another_greeting})
    assert _trial["result"] == "欢迎新同学" and len(_greetings) == 1, (
        "运行一次 greet，使用它本次返回的问候语。"
    )
