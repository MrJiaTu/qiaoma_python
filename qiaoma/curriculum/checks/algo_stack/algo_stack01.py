with _check_cases.case("括号配对"):
    assert is_valid("()[]{}") is True
    assert is_valid("(]") is False
    assert is_valid("(") is False
    assert is_valid("([{}])") is True

with _check_cases.case("栈顶和顺序"):
    assert is_valid("([)]") is False, "闭括号必须匹配最近的开括号。"
    assert is_valid(")(") is False, "没有开括号时，不能接受闭括号。"
