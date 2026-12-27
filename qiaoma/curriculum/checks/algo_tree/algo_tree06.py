with _check_cases.case("基础示例"):
    assert level_order(root) == [[3], [9, 20], [15, 7]]
    assert level_order(None) == []
    assert level_order(TreeNode(1)) == [[1]]

with _check_cases.case("左右分支都有空位"):
    _tree = TreeNode(0, TreeNode(1, None, TreeNode(3)), TreeNode(2, TreeNode(4)))
    assert level_order(_tree) == [[0], [1, 2], [3, 4]], "只收集实际存在的节点，并保持每层从左到右。"
