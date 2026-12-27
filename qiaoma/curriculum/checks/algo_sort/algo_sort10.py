with _check_cases.case("基础示例"):
    assert age_sort([25, 3, 88, 25, 3]) == [3, 3, 25, 25, 88]
    assert age_sort([]) == []
    assert age_sort([0, 130]) == [0, 130]

with _check_cases.case("重复边界值"):
    assert age_sort([130, 0, 1, 0, 130]) == [0, 0, 1, 130, 130], "0 和 130 都是合法年龄。"

if hasattr(_check_cases, "measure_comparisons"):
    with _check_cases.case("统计各年龄出现次数"):
        _values = [(i * 41) % 131 for i in range(4096)]
        _result, _count = _check_cases.measure_comparisons(age_sort, _values)
        assert _result == sorted(_values), "所有年龄都要按出现次数写回。"
        assert _count <= 4 * len(_values), "试试按年龄计数，避免反复比较整份名单。"
