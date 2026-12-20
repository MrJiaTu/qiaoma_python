import math as _math

_check_cases("total", [("两笔账单", None, 20.5)], "把每行第二列金额转为数值再相加。")
for _name, _data, _expected in [
    ("单笔小数", "笔,1.25", 1.25),
    ("同名商品", "茶,2.1\n茶,0.2\n水,3.0\n", 5.3),
    ("空账单", "", 0),
]:
    with _check_cases.case(_name):
        _sum = _check_cases.replay_file("bill.csv", _data)["total"]
        assert _math.isclose(_sum, _expected, abs_tol=1e-9, rel_tol=0), (
            "从 0 开始累计，逐行处理每笔金额，不要漏掉同名项目。"
        )
