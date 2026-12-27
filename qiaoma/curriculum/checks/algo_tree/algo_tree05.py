with _check_cases.case("基础示例"):
    assert max_depth(root) == 3
    assert max_depth(TreeNode(1)) == 1
    assert max_depth(None) == 0

with _check_cases.case("只有左分支"):
    _tree = TreeNode(1, TreeNode(2, TreeNode(3, TreeNode(4))))
    assert max_depth(_tree) == 4, "每一层都要计算，取两侧的较大深度。"
