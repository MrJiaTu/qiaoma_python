with _check_cases.case("基础示例"):
    assert simplify_path("/a/./b/../../c/") == "/c"
    assert simplify_path("/../") == "/"
    assert simplify_path("/home//foo/") == "/home/foo"

with _check_cases.case("连续圆点"):
    assert simplify_path("/a/.../b/../.c") == "/a/.../.c", "只有单独的 . 和 .. 有特殊含义。"
    assert simplify_path("/../../a//") == "/a", "根目录不能再向上。"
