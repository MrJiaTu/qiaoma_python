with _check_cases.case("已借出的书"):
    assert book.is_borrowed is True, "调用 borrow 后应把这本书标记为借出。"

with _check_cases.case("未借出的书"):
    assert Book("史记").is_borrowed is False, "新书的初始状态应为未借出。"

with _check_cases.case("只借一本"):
    _a, _b = Book("诗经"), Book("论语")
    _b.borrow()
    assert _b.is_borrowed is True and _a.is_borrowed is False, (
        "请让 borrow 更新调用它的这一本书，别影响其他图书。"
    )
