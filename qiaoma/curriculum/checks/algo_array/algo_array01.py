with _check_cases.case("下标升序"):
    assert two_sum([2, 7, 11, 15], 9) == [0, 1]
    assert two_sum([3, 2, 4], 6) == [1, 2]

with _check_cases.case("相同数字，不同位置"):
    assert two_sum([3, 3], 6) == [0, 1], "相同的数可以来自两个下标。"
    assert two_sum([3], 6) == [], "同一个位置不能用两次。"

with _check_cases.case("无解与负数"):
    assert two_sum([1, 2, 3], 100) == []
    assert two_sum([-4, 1, 3, 0], -1) == [0, 2]
