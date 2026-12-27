import ast as _ast

with _check_cases.case("十天总额"):
    assert total == 55, "请把第 1 天到第 10 天的存款都加进去。"

with _check_cases.case("用循环累加"):
    assert any(isinstance(_n, (_ast.For, _ast.While, _ast.comprehension))
               for _n in _ast.walk(_check_cases.tree())), "请用循环逐日计算存款总额。"
