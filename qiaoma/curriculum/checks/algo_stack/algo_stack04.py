class _Stack(list):
    """检查题目提供的栈只能从末尾弹出，避免用列表头删模拟出队。"""

    def pop(self, index=-1):
        assert index in (-1, len(self) - 1), (
            "栈只能从末尾弹出。试试用第二个栈将顺序反过来。"
        )
        return super().pop(index)


with _check_cases.case("先进先出"):
    _queue = MyQueue()
    for _item in (1, 2, 3):
        _queue.push(_item)
    assert [_queue.pop(), _queue.pop()] == [1, 2], "最早放入的元素应最先出队。"
    _queue.push(4)
    assert [_queue.pop(), _queue.pop()] == [3, 4], "旧元素出队后才轮到新元素。"

with _check_cases.case("只从栈顶弹出"):
    _queue = MyQueue()
    for _attr in ("a", "b"):
        if isinstance(getattr(_queue, _attr, None), list):
            setattr(_queue, _attr, _Stack())
    for _item in (0, 2, 0):
        _queue.push(_item)
    assert [_queue.pop() for _ in range(3)] == [0, 2, 0], (
        "重复值和零也要按进入队列的顺序返回。"
    )

with _check_cases.case("两个队列交替使用"):
    _first, _second = MyQueue(), MyQueue()
    _first.push("甲")
    _second.push("乙")
    assert _first.pop() == "甲" and _second.pop() == "乙", "不同队列的数据应分开保存。"
    _first.push("丙")
    assert _first.pop() == "丙", "取空之后应当能继续使用队列。"
