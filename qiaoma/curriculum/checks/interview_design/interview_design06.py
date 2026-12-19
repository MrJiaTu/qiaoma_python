# 只验证唯一性，不规定二进制或十进制的编码方式。
_first, _second = Snowflake(1), Snowflake(2)
_ids = {_first.next_id(100) for _ in range(101)}
assert len(_ids) == 101, "同一毫秒内连续生成 101 个 ID，序号不能重复。"
_other_id = _second.next_id(100)
assert _other_id not in _ids, (
    "序号增长后与另一台机器的 ID 重复，请检查各字段预留的空间。"
)
_ids.add(_other_id)
_next = {_first.next_id(101), _second.next_id(101)}
assert len(_next) == 2 and _next.isdisjoint(_ids), (
    "进入下一毫秒后，两台机器的 ID 也必须保持唯一。"
)
