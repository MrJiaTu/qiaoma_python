import inspect as _inspect
import tracemalloc as _memory

with _check_cases.case("从第 1 页到末页"):
    _pages = page_numbers(5)
    assert _inspect.isgenerator(_pages), "请用 yield 返回生成器，逐页产生页码。"
    assert list(_pages) == [1, 2, 3, 4, 5], "从 1 开始，最后一页也要产出。"

with _check_cases.case("单页和空结果"):
    assert list(page_numbers(1)) == [1] and list(page_numbers(0)) == [], (
        "只有一页时产出 1，没有结果时不产生页码。"
    )

with _check_cases.case("只翻第一页"):
    # 只拿一个页码。即使列表只保存引用，五万个位置也会超过这个上限。
    _memory.start()
    try:
        _pages = page_numbers(50000)
        assert next(_pages, None) == 1, "总页数变大也要从第一页开始。"
        _peak = _memory.get_traced_memory()[1]
    finally:
        _memory.stop()
    assert _peak < 128 * 1024, "不要先生成整张页码表。用户只翻了一页。"
