with _check_cases.case("三本馆藏"):
    assert count == 3, "请在 count 中保存数量。"

with _check_cases.case("空馆"):
    _branch = Library()
    _branch.books = []
    assert _branch.count_books() == 0, "空馆应返回 0。"

with _check_cases.case("新增馆藏"):
    _branch = Library()
    _branch.books = ["西游记"]
    _branch.books.append("论语")
    assert _branch.count_books() == 2, "每次调用都要重新统计当前的 books。"
