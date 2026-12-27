import ast as _ast

with _check_cases.case("包含上限"):
    assert total == 5050, "别漏掉最后一项 100。"

with _check_cases.case("while 循环"):
    assert any(isinstance(_n, _ast.While) for _n in _ast.walk(_check_cases.tree())), (
        "这道题请用 while 控制循环，注意更新计数变量。"
    )
