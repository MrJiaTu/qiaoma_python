with _check_cases.case("不同长度"):
    assert add_strings("123", "45") == "168"
    assert add_strings("0", "0") == "0"

with _check_cases.case("连续进位"):
    assert add_strings("999", "1") == "1000"
    assert add_strings("81", "99999999") == "100000080", "短的一串算完后还要处理进位。"
