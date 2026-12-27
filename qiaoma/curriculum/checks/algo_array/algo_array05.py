with _check_cases.case("移动零"):
    a = [0, 1, 0, 3, 12]
    move_zeroes(a)
    assert a == [1, 3, 12, 0, 0], f"0 要移到最后：{a}"
    b = [0, 0, 1]
    move_zeroes(b)
    assert b == [1, 0, 0]

with _check_cases.case("保留非零项顺序"):
    c = [0, 3, 0, -1, 3, 0]
    move_zeroes(c)
    assert c == [3, -1, 3, 0, 0, 0], "只移动零，非零项的先后顺序不能变。"
