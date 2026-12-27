with _check_cases.case("基础示例"):
    assert edit_distance("马", "妈") == 1
    assert edit_distance("kitten", "sitting") == 3
    assert edit_distance("", "abc") == 3
    assert edit_distance("same", "same") == 0

with _check_cases.case("删除和替换"):
    assert edit_distance("练习", "") == 2, "变成空串需要删除全部字符。"
    assert edit_distance("甲乙", "乙甲") == 2, "交换相邻字符不算一步操作。"
