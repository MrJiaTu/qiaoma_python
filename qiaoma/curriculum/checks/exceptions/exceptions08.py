def _reject(phone):
    raise ValueError("号码含有空格")


def _accept(phone):
    return None


_check_cases(
    "error",
    [
        ("号码过短", None, "手机号必须是 11 位"),
        ("消息变化", {"validate": _reject}, "号码含有空格"),
        ("校验成功", {"validate": _accept}, None),
    ],
    "用 except ValueError as e 接收异常，从 e 提取实际错误消息，正常时保留 None。",
)
