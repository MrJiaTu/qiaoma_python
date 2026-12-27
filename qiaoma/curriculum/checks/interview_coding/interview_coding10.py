with _check_cases.case("基础示例"):
    assert trap([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]) == 6
    assert trap([4, 2, 0, 3, 2, 5]) == 9
    assert trap([]) == 0
    assert trap([1, 0]) == 0

with _check_cases.case("低侧限制水位"):
    assert trap([5, 0, 0, 2]) == 4 and trap([2, 0, 0, 5]) == 4, "水位由左右两侧较低的最高点决定。"
    assert trap([1, 2, 3, 4]) == 0
