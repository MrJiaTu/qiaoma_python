with _check_cases.case("同一天只查一次"):
    assert query_count == 2, "重复查询同一天应直接使用缓存。"

with _check_cases.case("缓存零值"):
    _seen = []
    _lookup = memo(lambda key: _seen.append(key) or 0)
    assert [_lookup(key) for key in ("甲", "乙", "甲")] == [0, 0, 0], "每次都应返回查询结果。"
    assert _seen == ["甲", "乙"], "即使结果为 0 也应复用已缓存的值。"

with _check_cases.case("不同日期和接口"):
    _queries = []
    _count = memo(lambda key: _queries.append(key) or len(_queries))
    assert [_count(key) for key in ("09-30", "10-01", "09-30")] == [1, 2, 1], (
        "按不同的查询参数保存并取回各自的结果。"
    )
    assert tickets("09-30") == "09-30:有票" and query_count == 2, "各接口要独立保存查询结果。"
