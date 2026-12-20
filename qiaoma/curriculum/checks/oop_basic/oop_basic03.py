with _check_cases.case("检索结果"):
    assert info == "《西游记》", "请确认 info 包含正确的书名号。"

with _check_cases.case("更换书名"):
    assert str(Book("红楼梦")) == "《红楼梦》", "让 __str__ 使用当前图书的真实书名。"

with _check_cases.case("调用 __str__"):
    assert Book.__str__ is not object.__str__, "请在 Book 中实现 __str__ 方法。"
    assert Book("三体").__str__() == "《三体》", "方法应返回用书名号包围的标题。"
