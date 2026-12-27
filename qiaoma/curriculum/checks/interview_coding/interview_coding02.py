with _check_cases.case("基础示例"):
    assert reverse_words("the sky is blue") == "blue is sky the"
    assert reverse_words("  hello   world  ") == "world hello"
    assert reverse_words("a") == "a"

with _check_cases.case("全为空格和中文"):
    assert reverse_words("   ") == ""
    assert reverse_words("  认真  敲码 ") == "敲码 认真", "原单词内部顺序应保持不变。"
