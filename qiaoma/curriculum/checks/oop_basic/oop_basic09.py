import ast as _ast

with _check_cases.case("普通图书"):
    assert is_book is True, "item 是 Book 的实例。"

with _check_cases.case("杂志"):
    assert _check_cases.replay({"item": Magazine()})["is_book"] is False, (
        "杂志不是图书，结果应为 False。"
    )

with _check_cases.case("图书子类"):
    # 必须使用本次运行中的 Book 作为父类，避免跨命名空间误判。
    _tree = _check_cases.tree()
    for _stmt in _tree.body:
        if isinstance(_stmt, (_ast.Assign, _ast.AnnAssign)) and _stmt.value:
            _targets = (
                _stmt.targets if isinstance(_stmt, _ast.Assign) else [_stmt.target]
            )
            if any(isinstance(t, _ast.Name) and t.id == "item" for t in _targets):
                _stmt.value = _ast.parse(
                    'type("Novel", (Book,), {})()', mode="eval"
                ).body
                break
    else:
        raise AssertionError("请保留 item 的初始赋值。")
    assert _check_cases.replay(tree=_tree)["is_book"] is True, (
        "Book 的子类实例也是图书，请用 isinstance 判断。"
    )
