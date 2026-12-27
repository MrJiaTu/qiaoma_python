import ast as _ast

with _check_cases.case("预测返回值"):
    assert answer == "2", "finally 中的 return 会覆盖 try 中待返回的值。"

with _check_cases.case("保留两个 return"):
    _functions = [node for node in _check_cases.tree().body
                  if isinstance(node, _ast.FunctionDef) and node.name == "f"]
    assert _functions and any(
        isinstance(node, _ast.Try)
        and any(isinstance(stmt, _ast.Return) for stmt in node.body)
        and any(isinstance(stmt, _ast.Return) for stmt in node.finalbody)
        for node in _functions[-1].body
    ), "保留 f 内的 try 和 finally，观察两个 return 的执行顺序。"
    assert result == 2 and f() == 2, "保留题面中的函数与实际运行结果。"

with _check_cases.case("读取函数实际结果"):
    assert _check_cases.replay({"f": lambda: 17}).get("result") == 17, (
        "请保留 result = f()，预测值填在 answer 中。"
    )
