with _check_cases.case("保留支付函数名"):
    assert name == "pay", "检查装饰后 pay 的名字。"


def _refund():
    """退还订单金额"""
    return 3


with _check_cases.case("保留其他函数的信息"):
    _wrapped = deco(_refund)
    assert _wrapped.__name__ == _refund.__name__, "从被装饰的函数取得名称，不能写死成 pay。"
    assert getattr(_wrapped, "__wrapped__", None) is _refund and _wrapped.__doc__ == _refund.__doc__, (
        "使用 wraps 保留被装饰函数的文档与原函数引用。"
    )

with _check_cases.case("不改变返回值"):
    assert deco(_refund)() == 3 and pay() == "已支付", "别丢掉原函数的返回值。"
