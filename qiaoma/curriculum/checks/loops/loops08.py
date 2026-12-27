import ast as _ast

with _check_cases.case("方阵总数"):
    assert total == 12, "每个连有 4 个排，每个排都要计数。"

with _check_cases.case("两层循环"):
    _loops = (_ast.For, _ast.While)
    assert any(
        (isinstance(_node, _loops) and any(
            isinstance(_child, _loops) for _stmt in _node.body for _child in _ast.walk(_stmt)
        ))
        or len(getattr(_node, "generators", [])) >= 2
        for _node in _ast.walk(_check_cases.tree())
    ), "请用嵌套循环，外层遍历连队，内层遍历各排。"
