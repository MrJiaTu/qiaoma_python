with _check_cases.case("频次降序"):
    assert top_k([1, 1, 1, 2, 2, 3], 2) == [1, 2]
    assert top_k([9, 3, 3, 7, 7, 7], 2) == [7, 3], "请按出现次数从高到低排列。"

with _check_cases.case("同频元素"):
    _result = top_k([1, 1, 2, 2, 3], 2)
    assert isinstance(_result, list) and sorted(_result) == [1, 2], "1 和 2 都出现两次，顺序不限。"

with _check_cases.case("边界值"):
    assert top_k([5], 1) == [5]
    assert top_k([5], 0) == [], "k 为零时不取元素。"
