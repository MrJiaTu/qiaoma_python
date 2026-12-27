with _check_cases.case("多组三元组"):
    assert three_sum([-1, 0, 1, 2, -1, -4]) == [[-1, -1, 2], [-1, 0, 1]]

with _check_cases.case("前后都有重复值"):
    assert three_sum([-2, 2, -2, 2, 0, 0, 0]) == [[-2, 0, 2], [0, 0, 0]], "找到一组后，跳过重复值。"
    assert three_sum([0, 0, 0, 0]) == [[0, 0, 0]]

with _check_cases.case("无解"):
    assert three_sum([1, 2]) == []
    assert three_sum([-1, 2, 3]) == []
