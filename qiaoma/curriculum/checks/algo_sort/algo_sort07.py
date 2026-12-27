for _name, _values in [
    ("单峰", [1, 2, 3, 1]),
    ("多峰任选", [1, 2, 1, 3, 5, 6, 4]),
    ("只有一个", [1]),
    ("一直爬坡", [-7, -5, -4, -2]),
    ("左端峰值", [4, 1]),
]:
    with _check_cases.case(_name):
        _i = find_peak(_values.copy())
        assert type(_i) is int and 0 <= _i < len(_values), "请返回有效下标，检查二分区间的边界。"
        assert (_i == 0 or _values[_i] > _values[_i - 1]) and (
            _i + 1 == len(_values) or _values[_i] > _values[_i + 1]
        ), "峰顶必须高于相邻元素，区间缩小时不要跳过候选位置。"

if hasattr(_check_cases, "measure_comparisons"):
    with _check_cases.case("长斜坡"):
        _index, _count = _check_cases.measure_comparisons(find_peak, range(4096))
        assert _index == 4095, "一直上升时最右端是峰。"
        assert _count <= 256, "根据中间位置两侧的高低缩小区间，避免扫描整段。"
