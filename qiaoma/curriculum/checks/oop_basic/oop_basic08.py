with _check_cases.case("借书后下载"):
    assert eb.downloaded is True, "调用电子书的 borrow 后应标记为已下载。"

with _check_cases.case("重写方法"):
    assert issubclass(EBook, Book) and EBook.borrow is not Book.borrow, (
        "请保留继承关系，并在 EBook 中重写 borrow。"
    )

with _check_cases.case("独立下载"):
    _first, _second = EBook("诗经"), EBook("论语")
    assert _first.downloaded is False, "未借阅的电子书应处于未下载状态。"
    _first.borrow()
    assert _first.downloaded is True and _second.downloaded is False, (
        "借阅时只更新当前电子书的下载状态。"
    )
