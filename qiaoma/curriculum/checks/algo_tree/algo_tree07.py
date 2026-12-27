with _check_cases.case("基础示例"):
    assert is_bst(good) is True
    assert is_bst(bad) is False, "3 在 5 的右子树里，不合法"
    assert is_bst(None) is True

with _check_cases.case("严格不等与祖先界限"):
    assert is_bst(TreeNode(2, TreeNode(2))) is False, "左子树的所有值都必须严格小于根。"
    assert is_bst(TreeNode(2, None, TreeNode(2))) is False, "右子树的所有值都必须严格大于根。"
    assert is_bst(TreeNode(2, None, TreeNode(4, TreeNode(2)))) is False, "右子树的下界来自祖先，等于下界也不合法。"
    assert is_bst(TreeNode(4, TreeNode(1, None, TreeNode(5)))) is False, "孙节点也必须满足祖先给定的范围。"
    assert is_bst(TreeNode(0, TreeNode(-1), TreeNode(1))) is True
