with _check_cases.case("基础示例"):
    assert results == [0, 1, 2], f"每个函数应记住自己的序号：{results}"

with _check_cases.case("重新创建，反向调用"):
    _a, _b, _c = make_funcs()
    assert [_c(), _b(), _a(), _c()] == [2, 1, 0, 2], "返回的各函数应记住自己的序号，与调用顺序无关。"
