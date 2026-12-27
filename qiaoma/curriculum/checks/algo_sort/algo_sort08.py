with _check_cases.case("基础示例"):
    assert my_sqrt(8) == 2
    assert my_sqrt(4) == 2
    assert my_sqrt(0) == 0
    assert my_sqrt(1) == 1
    assert my_sqrt(2) == 1, "2 的平方根介于 1 和 2 之间，向下取整应为 1。"
    assert my_sqrt(15) == 3

with _check_cases.case("完全平方数两侧"):
    assert my_sqrt(99999999) == 9999, "差一才是完全平方数时应向下取整。"
    assert my_sqrt(100000001) == 10000
    _root = 10**10
    assert my_sqrt(_root * _root - 1) == _root - 1, "大整数也要向下取整，试试用整数乘法比较平方值。"
