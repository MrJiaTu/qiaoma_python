with _check_cases.case("基础示例"):
    assert my_sqrt(8) == 2
    assert my_sqrt(4) == 2
    assert my_sqrt(0) == 0
    assert my_sqrt(1) == 1
    assert my_sqrt(15) == 3

with _check_cases.case("完全平方数两侧"):
    assert my_sqrt(99999999) == 9999, "差一才是完全平方数时应向下取整。"
    assert my_sqrt(100000001) == 10000
