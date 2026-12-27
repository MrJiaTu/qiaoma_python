with _check_cases.case("常见窗口"):
    assert length_of_longest("abcabcbb") == 3
    assert length_of_longest("bbbbb") == 1
    assert length_of_longest("pwwkew") == 3
    assert length_of_longest("") == 0

with _check_cases.case("窗口不能倒退"):
    assert length_of_longest("abba") == 2, "旧字符可能已在左边界之外。"
    assert length_of_longest("dvdf") == 3, "重复后仍能保留一部分窗口。"
    assert length_of_longest("敲码敲代码") == 3
