with _check_cases.case("两侧与自身"):
    assert lca(root, 5, 1) == 3 and lca(root, 6, 8) == 3, (
        "两侧各找到一个目标时，当前节点就是公共祖先。"
    )
    assert lca(root, 5, 2) == 5, "目标节点也可以是另一个目标的祖先。"

with _check_cases.case("节点值为零"):
    assert lca(root, 0, 8) == 1, "节点值 0 表示找到了目标，只有 None 才表示没找到。"
    _tree = TreeNode(3, TreeNode(0, TreeNode(6), TreeNode(2)), TreeNode(1))
    assert lca(_tree, 6, 2) == 0, "公共祖先的值为 0 时也要向上返回。"

with _check_cases.case("右侧较深的分支"):
    _tree = TreeNode(4, None, TreeNode(-2, TreeNode(3), TreeNode(-7, TreeNode(0))))
    assert lca(_tree, 0, -7) == -7 and lca(_tree, -7, 0) == -7, (
        "负数也是有效的节点值，两个目标的先后顺序不影响结果。"
    )
    assert lca(_tree, 3, 0) == -2, "左侧为空时，请继续向上返回右子树的结果。"
