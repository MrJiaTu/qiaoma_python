from decimal import Decimal as _Decimal
from unittest.mock import patch as _patch

with _check_cases.case("精确金额"):
    assert isinstance(total, _Decimal) and total == _Decimal("0.3"), (
        "请从十进制字符串构造 Decimal 金额后相加，避免带入浮点误差。"
    )

# 两笔金额直接写在表达式中，没有变量可替换。观察构造时是否分别传入两笔金额。
with _check_cases.case("核对两笔账"):
    with _patch("decimal.Decimal", wraps=_Decimal) as _amount:
        _result = _check_cases.replay()["total"]
    assert _amount.call_count >= 2 and _result == _Decimal("0.3"), (
        "分别把两笔金额转换成 Decimal 后再求和。"
    )
