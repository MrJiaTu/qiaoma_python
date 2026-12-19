assert lca(root, 5, 1) == 3
assert lca(root, 5, 2) == 5
assert lca(root, 6, 8) == 3
assert lca(root, 0, 8) == 1, "节点值 0 表示找到了目标，只有 None 才表示没找到。"

# 在左子树中找到值为 0 的公共祖先后，还要把它传回上层。
_tree = TreeNode(3, TreeNode(0, TreeNode(6), TreeNode(2)), TreeNode(1))
assert lca(_tree, 6, 2) == 0, "最近公共祖先的值也可以是 0，向上返回时不能丢掉它。"
