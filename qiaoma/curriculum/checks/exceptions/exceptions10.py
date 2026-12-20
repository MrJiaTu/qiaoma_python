import ast as _ast

with _check_cases.case("下单成功"):
    assert status == "成功", "正常下单后应标记为成功。"

with _check_cases.case("下单失败"):
    _tree = _check_cases.tree()
    _attempt = next(
        (n for n in _ast.walk(_tree) if isinstance(n, _ast.Try) and n.orelse), None
    )
    assert _attempt, "将成功分支放在 try / except 后的 else 中。"
    _attempt.body = _ast.parse("raise ValueError()").body
    assert _check_cases.replay(tree=_tree)["status"] == "失败", (
        "遇到 ValueError 后应保留失败状态，不能又写成成功。"
    )

with _check_cases.case("核对 else"):
    _tree = _check_cases.tree()
    _attempt = next(
        (n for n in _ast.walk(_tree) if isinstance(n, _ast.Try) and n.orelse), None
    )
    assert _attempt, "请补上 else 分支。"
    _attempt.orelse = [_ast.Pass()]
    assert _check_cases.replay(tree=_tree).get("status") != "成功", (
        "成功状态要由 else 分支设置。"
    )
