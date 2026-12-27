from dataclasses import fields as _fields, is_dataclass as _is_dataclass

with _check_cases.case("菜名与价格"):
    assert order.dish == "黄焖鸡" and order.price == 25.0, "检查初始化后的菜名和价格。"

with _check_cases.case("数据类字段"):
    assert _is_dataclass(Order) and Order.__dataclass_params__.init, (
        "请用 dataclass 自动生成初始化方法。"
    )
    assert {"dish", "price"} <= {f.name for f in _fields(Order)}, (
        "将菜名和价格都写成带类型注解的数据类字段。"
    )

with _check_cases.case("第二份订单"):
    _other = Order("水饺", 5.25)
    assert (_other.dish, _other.price) == ("水饺", 5.25), "订单应保存本次传入的字段值。"
