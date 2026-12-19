assert m1 == 1 and m2 == 3, f"最小值应随弹出更新：{m1}/{m2}"

_stack = MinStack()
for _value in (4, -2, -2, 3):
    _stack.push(_value)
for _removed, _minimum in ((3, -2), (-2, -2), (-2, 4)):
    assert _stack.pop() == _removed and _stack.get_min() == _minimum, (
        "相同的最小值出现多次时，弹出其中一个仍应保留另一个。"
    )


# 仅统计查询时发生的比较，不限定辅助栈的名字或数据结构。
def _observe(compare):
    def measured(self, other):
        global _comparisons
        _comparisons += 1
        return compare(self, other)

    return measured


class _Number(int):
    __lt__ = _observe(int.__lt__)
    __le__ = _observe(int.__le__)
    __gt__ = _observe(int.__gt__)
    __ge__ = _observe(int.__ge__)


_comparisons = 0
_stack = MinStack()
for _value in range(512, 0, -1):
    _stack.push(_Number(_value))
_comparisons = 0
assert _stack.get_min() == 1, "连续压入更小的元素后，应能取到最新的最小值。"
assert _comparisons <= 8, "查询最小值时请读取已维护的最小值，避免重新扫描整个栈。"
