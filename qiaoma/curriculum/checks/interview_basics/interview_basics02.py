with _check_cases.case("基础示例"):
    assert r1 == ["苹果"] and r2 == ["香蕉"], f"两次调用不应共享列表：{r1}/{r2}"

with _check_cases.case("显式传入空列表"):
    _items = []
    assert add_item("梨", _items) is _items, "传入的空列表也必须保留。"
    add_item("李", _items)
    assert _items == ["梨", "李"], "应修改调用者传入的列表。"
    assert add_item("橙") == ["橙"]
