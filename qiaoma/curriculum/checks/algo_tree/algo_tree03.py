with _check_cases.case("基础示例"):
    assert has_cycle(h) is True, "1→2→3→2 有环"
    assert has_cycle(build([1, 2])) is False
    assert has_cycle(build([])) is False

with _check_cases.case("自环与相同节点值"):
    _head = build([7])
    _head.next = _head
    assert has_cycle(_head) is True, "节点也可能指向自身。"
    assert has_cycle(build([7, 7, 7])) is False, "值相同的节点不一定是同一节点。"
