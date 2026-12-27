with _check_cases.case("累计三站"):
    assert n == 3, "每次记录后都要更新累计站数。"

with _check_cases.case("不同骑手"):
    _other = make_tracker()
    assert (_other("甲"), track("将台"), _other("乙")) == (1, 4, 2), (
        "各条轨迹应独立计数，不能共享同一段历史。"
    )

with _check_cases.case("重复到站"):
    _rider = make_tracker()
    assert [_rider("甲") for _ in range(6)] == [1, 2, 3, 4, 5, 6], (
        "每次到站都应追加记录，包括重复的站点。"
    )
