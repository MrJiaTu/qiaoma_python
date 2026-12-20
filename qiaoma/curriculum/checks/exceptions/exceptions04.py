import ast as _ast

with _check_cases.case("转账失败"):
    assert logged is True, "发生除零异常后也要记录日志。"

with _check_cases.case("转账成功"):
    _tree = _check_cases.tree()
    _attempt = next(
        (n for n in _ast.walk(_tree) if isinstance(n, _ast.Try) and n.finalbody), None
    )
    assert _attempt, "请用 finally 保证无论成功还是失败都会记录日志。"
    _attempt.body = [_ast.Pass()]
    assert _check_cases.replay(tree=_tree)["logged"] is True, (
        "正常完成时同样需要记录日志。"
    )

with _check_cases.case("核对 finally"):
    _tree = _check_cases.tree()
    _attempt = next(
        (n for n in _ast.walk(_tree) if isinstance(n, _ast.Try) and n.finalbody), None
    )
    assert _attempt, "请将写日志的操作放在 finally 块内。"
    _attempt.finalbody = [_ast.Pass()]
    assert _check_cases.replay(tree=_tree).get("logged") is not True, (
        "检查 logged 的赋值位置，确保它确实由 finally 设置。"
    )
