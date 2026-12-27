with _check_cases.case("读取余额"):
    assert value == 88 and Account(0).balance == 0, "读取属性时应返回这个账户的余额。"

with _check_cases.case("只读属性"):
    assert isinstance(Account.balance, property), "请用 @property 定义 balance。"
    try:
        acc.balance = 0
    except AttributeError:
        pass
    else:
        raise AssertionError("只读余额不应允许直接赋值。")
