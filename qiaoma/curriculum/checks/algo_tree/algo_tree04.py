with _check_cases.case("基础示例"):
    assert to_list(remove_nth(build([1, 2, 3, 4, 5]), 2)) == [1, 2, 3, 5]
    assert to_list(remove_nth(build([1]), 1)) == []
    assert to_list(remove_nth(build([1, 2]), 1)) == [1]

with _check_cases.case("删除头节点"):
    assert to_list(remove_nth(build([4, 2, 1]), 3)) == [2, 1], "删除头节点后要返回新的链表头。"
