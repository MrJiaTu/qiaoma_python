with _check_cases.case("连续编号"):
    assert t1 == "T1" and ticket() == "T2", "从 T1 开始，每次取票序号加一。"

with _check_cases.case("交替取号"):
    _a, _b = make_ticket(), make_ticket()
    assert (_a(), _b(), _b(), _a()) == ("T1", "T1", "T2", "T2"), (
        "每个编号器都应有自己的计数。"
    )

with _check_cases.case("跨过十位"):
    _next = make_ticket()
    assert [_next() for _ in range(12)] == [f"T{i}" for i in range(1, 13)], (
        "同一个编号器要一直累加，不能重复或截断序号。"
    )
