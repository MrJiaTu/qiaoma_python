with _check_cases.case("保留原列表"):
    assert affected is False, "深拷贝后改 b 不应影响 a。"
    assert b[0] == ["购物车", 1, "已修改"] and a[0] == ["购物车", 1]

with _check_cases.case("更深的嵌套"):
    _items = [["书单", 3], ["清单", {"数量": 5}]]
    _trial = _check_cases.replay({"a": _items})
    _trial["b"][1][1]["数量"] = 9
    assert _trial["a"] == [["书单", 3], ["清单", {"数量": 5}]], "内层的列表和字典也应独立。"
    assert _trial["b"][0] == ["书单", 3, "已修改"]
