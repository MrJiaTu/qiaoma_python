with _check_cases.case("清理和省略"):
    assert short_name("  桂林北站  ", 3) == "桂林…", "先去掉首尾空白，省略号本身占一格。"
    assert short_name("  杭州东  ", 3) == "杭州东", "清理后刚好放得下，不需要省略号。"

with _check_cases.case("只剩一格"):
    assert short_name("北京", 1) == "…", "只有一格时，超长的站名只能显示省略号。"
    assert short_name("西", 1) == "西", "单个字符能放入一格，应保留原字。"

with _check_cases.case("空白和空串"):
    assert short_name(" A B\n", 8) == "A B", "保留内部空格，去掉首尾的空白字符。"
    assert short_name("\t  \n", 1) == "", "纯空白站名应返回空字符串。"
    assert short_name("", 5) == "", "空串无需截断或补齐。"
