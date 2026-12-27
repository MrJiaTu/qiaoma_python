# 验证给定场景下的唯一性，不规定二进制或十进制的编码方式。
with _check_cases.case("同一毫秒连续发号"):
    _worker = Snowflake(1)
    _ids = {_worker.next_id(100) for _ in range(101)}
    assert len(_ids) == 101, "同一毫秒内连续生成 101 个 ID，序号不能重复。"

with _check_cases.case("相邻机器号"):
    _used = set()
    for _number in (0, 1, 2):
        _worker = Snowflake(_number)
        _batch = {_worker.next_id(100) for _ in range(101)}
        assert _used.isdisjoint(_batch), "不同机器的 ID 发生重复，请检查机器号和序号各自的空间。"
        _used.update(_batch)

with _check_cases.case("时间戳从零开始"):
    _machines = (Snowflake(1), Snowflake(2))
    _seen = set()
    for _ts in (0, 1, 3):
        _batch = {_machine.next_id(_ts) for _machine in _machines for _ in range(101)}
        assert len(_batch) == 202 and _seen.isdisjoint(_batch), (
            "跨毫秒或跨机器后，每次发出的 ID 仍须唯一。"
        )
        _seen.update(_batch)
