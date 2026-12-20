import ast as _ast

with _check_cases.case("五个摊位"):
    assert areas == [1, 4, 9, 16, 25], "逐个计算编号的平方。"

# 题面直接给出编号范围，没有可替换的输入变量。用新的编号测试推导式。
with _check_cases.case("修改摊位编号"):
    _tree = _check_cases.tree()
    _comps = [n for n in _ast.walk(_tree) if isinstance(n, _ast.ListComp)]
    assert _comps, "请用列表推导式计算不同编号的平方。"
    _comps[0].generators[0].iter = _ast.parse("[2, 6, 8]", mode="eval").body
    assert _check_cases.replay(tree=_tree)["areas"] == [4, 36, 64], (
        "计算平方时使用当前编号，不要让结果依赖固定顺序。"
    )
