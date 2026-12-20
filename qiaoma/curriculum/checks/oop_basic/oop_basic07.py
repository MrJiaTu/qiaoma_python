with _check_cases.case("电子书示例"):
    assert isinstance(eb, Book) and eb.fmt == "epub", "电子书应属于 Book 并记住格式。"

with _check_cases.case("继承关系"):
    assert issubclass(EBook, Book) and EBook is not Book, "请让 EBook 继承 Book。"

with _check_cases.case("不同书名与格式"):
    _ebook = EBook("史记", "pdf")
    assert (_ebook.title, _ebook.fmt) == ("史记", "pdf"), (
        "初始化电子书时既要保留图书的书名，也要保存传入的格式。"
    )
