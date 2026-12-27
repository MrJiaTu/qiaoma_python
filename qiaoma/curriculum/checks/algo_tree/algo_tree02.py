with _check_cases.case("基础示例"):
    merged = merge_two(build([1, 3, 5]), build([2, 4, 6]))
    assert to_list(merged) == [1, 2, 3, 4, 5, 6]
    assert to_list(merge_two(build([]), build([1]))) == [1]

with _check_cases.case("重复值与尾部"):
    _merged = merge_two(build([1, 2, 2, 5]), build([1, 2]))
    assert to_list(_merged) == [1, 1, 2, 2, 2, 5], "保留所有节点，别漏掉第一条链表的尾部。"
    assert to_list(merge_two(build([1]), None)) == [1]
