# 固定位置，避免不同进程的随机哈希种子使合法误报被判错。
class _FixedBloomFilter(BloomFilter):
    def _hashes(self, item):
        return {"A": [0, 1], "B": [1, 2], "C": [0, 1], "D": [2, 3], "E": [4, 4]}[item]


with _check_cases.case("空表和首次添加"):
    _filter = _FixedBloomFilter()
    assert _filter.might_contain("A") is False, "空过滤器应判定为一定不存在。"
    _filter.add("A")
    assert _filter.might_contain("A") is True, "已添加的元素不能漏报。"

with _check_cases.case("部分与完全重合"):
    _filter = _FixedBloomFilter()
    _filter.add("A")
    assert _filter.might_contain("B") is False, "只有部分位置重合，仍有目标位为假。"
    assert _filter.might_contain("C") is True, "全部位置重合时只能判断为可能存在，允许误报。"
    _filter.add("D")
    assert _filter.might_contain("A") is True, "添加新元素不应清空原先的位。"
    assert _filter.might_contain("B") is True, "不同元素也可能共同置满另一元素的所有目标位。"

with _check_cases.case("重复添加和重复下标"):
    _filter = _FixedBloomFilter()
    _filter.add("A")
    _filter.add("A")
    _filter.add("E")
    assert _filter.might_contain("A") is True and _filter.might_contain("E") is True, (
        "已置为真的位置应保持为真，不能重复添加一次就复原。"
    )
