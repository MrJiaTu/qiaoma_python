import ast as _ast

with _check_cases.case("只加单号"):
    assert total == 100, "检查 1 到 20 中哪些日期应参与累加。"

with _check_cases.case("按日期遍历"):
    assert any(isinstance(_n, (_ast.For, _ast.While, _ast.comprehension))
               for _n in _ast.walk(_check_cases.tree())), "请逐个遍历日期，跳过双号。"
