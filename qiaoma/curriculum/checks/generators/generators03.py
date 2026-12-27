from inspect import isgenerator as _isgenerator
from math import isclose as _isclose

with _check_cases.case("分三期"):
    _bills = installments(6000, 3)
    assert _isgenerator(_bills), "要用 yield 逐期产生金额。"
    assert list(_bills) == [2000.0] * 3, "每期金额相同，期数由 months 决定。"

with _check_cases.case("不能整除"):
    assert list(installments(17, 2)) == [8.5, 8.5], "每期金额应保留小数。"

with _check_cases.case("一期与半年"):
    for _months in (1, 6):
        _stream = installments(25, _months)
        for _ in range(_months):
            _amount = next(_stream, None)
            assert isinstance(_amount, (int, float)) and _isclose(_amount, 25 / _months), (
                "按传入的期数逐期产出，不要提前停止或舍掉金额的小数部分。"
            )
        assert next(_stream, ...) is ..., "期数已满后不再产生账单。"
