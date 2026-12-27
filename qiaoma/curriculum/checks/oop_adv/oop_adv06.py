with _check_cases.case("红包合并"):
    assert isinstance(merged, RedPacket) and abs(merged.amount - 15.4) < 1e-9, "合并后应得到金额之和的新红包。"

with _check_cases.case("保留原红包"):
    _a, _b = RedPacket(0.1), RedPacket(0.2)
    _result = _a + _b
    assert isinstance(_result, RedPacket) and abs(_result.amount - 0.3) < 1e-9, "新红包应包含两份金额之和。"
    assert _result is not _a and _result is not _b and (_a.amount, _b.amount) == (0.1, 0.2), "请创建新对象，保留两个原红包。"
