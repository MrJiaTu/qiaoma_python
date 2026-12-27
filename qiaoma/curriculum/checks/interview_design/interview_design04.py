with _check_cases.case("总额守恒"):
    import random as _random

    _random.seed(7)
    for _total, _count in [(1000, 10), (19, 7), (101, 2), (152, 19)]:
        _packets = split_red_packet(_total, _count)
        assert isinstance(_packets, list) and len(_packets) == _count, "返回指定数量的红包列表。"
        assert all(type(p) is int and p >= 1 for p in _packets), "金额是分，每个红包至少 1 分且必须是整数。"
        assert sum(_packets) == _total, "总额必须守恒。"

with _check_cases.case("刚好够分"):
    assert split_red_packet(8, 8) == [1] * 8, "记得为剩下每人预留至少 1 分。"
    assert split_red_packet(1, 1) == [1] and split_red_packet(35, 1) == [35]

with _check_cases.case("随机拆分"):
    _samples = {tuple(split_red_packet(1000, 10)) for _ in range(5)}
    assert len(_samples) > 1, "相同的总额和人数应有机会得到不同的分配结果。"
