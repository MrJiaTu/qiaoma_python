with _check_cases.case("两次上架"):
    assert lib.books == ["西游记", "水浒传"], "添加新书时请保留之前的馆藏。"

with _check_cases.case("同名图书"):
    _branch = Library()
    for _title in ["诗经", "史记", "诗经"]:
        _branch.add_book(_title)
    assert _branch.books == ["诗经", "史记", "诗经"], "每次上架都要按顺序保留一本书。"

with _check_cases.case("分馆独立"):
    _a, _b = Library(), Library()
    _a.add_book("红楼梦")
    assert _a.books == ["红楼梦"] and _b.books == [], "每个分馆应有自己的藏书列表。"
