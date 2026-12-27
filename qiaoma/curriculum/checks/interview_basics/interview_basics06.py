import ast as _ast

with _check_cases.case("判断能否用作键"):
    assert answer == "不可以", "普通列表不可哈希，不能作为字典的键。"

with _check_cases.case("列表触发 TypeError"):
    assert ok is False, "请保留使用列表作键的实验，观察实际捕获的异常。"

with _check_cases.case("换成整数元组"):
    # 只转换被用作字典键的列表。学员可能先构造、追加，再将列表用作键。
    def _as_key(expression):
        call = _ast.parse(
            "(lambda k: tuple(k) if isinstance(k, list) else k)(key)", mode="eval"
        ).body
        call.args[0] = expression
        return _ast.copy_location(call, expression)

    class _UseTuple(_ast.NodeTransformer):
        def visit_Dict(self, node):
            node.keys = [_as_key(k) if k is not None else k for k in node.keys]
            return node

        def visit_Subscript(self, node):
            if isinstance(node.ctx, _ast.Store) and not isinstance(node.slice, _ast.Slice):
                node.slice = _as_key(node.slice)
            return node

    _trial = _check_cases.replay(tree=_UseTuple().visit(_check_cases.tree()))
    assert _trial.get("ok") is True, "请保留用列表作字典键的实验，根据异常设置 ok。"
