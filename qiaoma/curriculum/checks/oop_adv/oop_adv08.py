with _check_cases.case("示例去重"):
    assert count == 2, "相同单号应去重。"

with _check_cases.case("值与哈希一致"):
    _a, _b, _c = Order("Z1"), Order("Z1"), Order("Z2")
    assert _a == _b and hash(_a) == hash(_b), "同一单号的不同对象应相等，且哈希相同。"
    assert _a != _c and len({_a, _b, _c}) == 2, "不能合并不同单号。"
