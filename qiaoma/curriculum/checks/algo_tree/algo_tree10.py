with _check_cases.case("基础示例"):
    assert inverted.val == 4
    assert inverted.left.val == 7 and inverted.right.val == 2
    assert inverted.right.left.val == 3 and inverted.right.right.val == 1

with _check_cases.case("空树和单侧分支"):
    assert invert(None) is None
    _tree = invert(TreeNode(0, None, TreeNode(1, TreeNode(2))))
    assert _tree.right is None and _tree.left.val == 1 and _tree.left.right.val == 2, "根以下的每个节点也要交换左右子树。"
