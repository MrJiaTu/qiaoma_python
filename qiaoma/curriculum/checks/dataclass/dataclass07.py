from typing import get_type_hints as _hints

with _check_cases.case("参数与返回类型"):
    assert _hints(shipping_fee) == {"weight": float, "base": float, "return": float}, (
        "请把两个参数和返回值都标注为 float。"
    )

with _check_cases.case("小数运费"):
    assert fee == 14.0 and shipping_fee(0.5, 1.25) == 2.75, "保留按实际公斤数计费的计算逻辑。"
