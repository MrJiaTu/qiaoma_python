for _name, _values in [
    ("五个节点", [1, 2, 3, 4, 5]),
    ("空链表", []),
    ("单个节点", [1]),
    ("重复值和零", [0, -1, 0, 4]),
]:
    with _check_cases.case(_name):
        _head = reverse_list(build(_values))
        for _expected in reversed(_values):
            assert _head is not None and _head.val == _expected, (
                "反转时先保留原来的后继节点，再改变指针方向。"
            )
            _head = _head.next
        assert _head is None, "原来的头节点应成为尾节点，不能形成环。"
