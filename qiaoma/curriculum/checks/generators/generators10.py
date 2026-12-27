with _check_cases.case("两次取值"):
    assert first == [0, 1, 4] and second == [0, 1, 4], f"两次都要完整：{first} / {second}"

with _check_cases.case("改变生成范围"):
    import ast as _ast

    _tree = _check_cases.tree()
    # 同时接受 range(3)、range(0, 3)、给上限起变量名等写法。
    _changed = False
    for _node in _ast.walk(_tree):
        if (isinstance(_node, _ast.Call) and isinstance(_node.func, _ast.Name)
                and _node.func.id == "range" and _node.args):
            _stop = 0 if len(_node.args) == 1 else 1
            _node.args[_stop] = _ast.Constant(5)
            _changed = True
    assert _changed, "请用 range 生成题目里的数字，计算每个数的平方。"
    _trial = _check_cases.replay(tree=_tree)
    assert _trial["first"] == _trial["second"] == [0, 1, 4, 9, 16], "范围变化后，两次都要得到完整的平方列表。"
