with _check_cases.case("逾期三天"):
    assert fee == 1.5, "确认每天是 0.5 元。"

for _name, _days, _cost in [
    ("当天归还", 0, 0),
    ("逾期一天", 1, 0.5),
    ("逾期两周", 14, 7),
]:
    with _check_cases.case(_name):
        assert Book().late_fee(_days) == _cost, "请用传入的实际逾期天数乘每天的费用。"
