with _check_cases.case("忽略大小写与符号"):
    assert is_palindrome("A man, a plan, a canal: Panama") is True
    assert is_palindrome("race a car") is False
    assert is_palindrome(".,") is True

with _check_cases.case("保留数字"):
    assert is_palindrome("0P") is False, "字母和数字都要参加比较。"
    assert is_palindrome("1-a1") is True
