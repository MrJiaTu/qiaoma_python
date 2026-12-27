with _check_cases.case("基础示例"):
    assert is_symmetric(sym) is True
    assert is_symmetric(asym) is False
    assert is_symmetric(None) is True

with _check_cases.case("形状与取值"):
    assert is_symmetric(TreeNode(0, TreeNode(1))) is False, "缺少镜像节点。"
    assert is_symmetric(TreeNode(0, TreeNode(1), TreeNode(2))) is False, "镜像位置的值也要相等。"
    assert is_symmetric(TreeNode(1)) is True
