with _check_cases.case("基础示例"):
    assert can_jump([2, 3, 1, 1, 4]) is True
    assert can_jump([3, 2, 1, 0, 4]) is False
    assert can_jump([0]) is True

with _check_cases.case("零和越过障碍"):
    assert can_jump([0, 2]) is False, "不可达的位置不能用于增加跳跃距离。"
    assert can_jump([2, 0, 0]) is True, "可以直接跳到最后一个位置。"
