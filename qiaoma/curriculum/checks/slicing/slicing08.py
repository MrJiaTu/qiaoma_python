for _case, _raw, _expected in [
    ("三笔价格", None, [3.5, 6.0, 12.5]),
    ("整元和零元", ["¥8", "¥0"], [8.0, 0.0]),
    ("多位小数", ["¥0.75", "¥19.90"], [0.75, 19.9]),
]:
    with _check_cases.case(_case):
        _values = (
            prices if _raw is None else _check_cases.replay({"raw": _raw})["prices"]
        )
        assert _values == _expected and all(isinstance(p, float) for p in _values), (
            "逐项去掉 ¥ 再转为浮点数，整元价格也要转成 float。"
        )
