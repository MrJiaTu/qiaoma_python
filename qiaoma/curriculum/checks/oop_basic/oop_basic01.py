with _check_cases.case("书名保存"):
    assert book.title == "西游记", "构造图书时应将书名保存到实例。"

with _check_cases.case("两本不同的书"):
    _a, _b = Book("水浒传"), Book("史记")
    assert (_a.title, _b.title) == ("水浒传", "史记"), (
        "每本书都有自己的书名，请使用传入的 title 设置属性。"
    )
