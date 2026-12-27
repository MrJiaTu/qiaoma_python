with _check_cases.case("未实现提示"):
    assert error == "必须实现", "基类 pay 应提醒子类实现接口。"

with _check_cases.case("新的子类"):
    class _AnotherPayment(Payment):
        pass

    try:
        _AnotherPayment().pay(3)
    except NotImplementedError:
        pass
    else:
        raise AssertionError("请在基类 pay 中抛出 NotImplementedError。")
