with _check_cases.case("基础示例"):
    c = LRUCache(2)
    c.put(1, 1)
    c.put(2, 2)
    assert c.get(1) == 1
    c.put(3, 3)
    assert c.get(2) == -1, "2 是最久未用，应被淘汰"
    c.put(4, 4)
    assert c.get(1) == -1
    assert c.get(3) == 3
    assert c.get(4) == 4

with _check_cases.case("更新已有键"):
    _cache = LRUCache(2)
    _cache.put(1, 8)
    _cache.put(2, 6)
    _cache.put(1, 0)
    _cache.put(3, 7)
    assert _cache.get(2) == -1, "更新已有键也要将它标为最近使用。"
    assert _cache.get(1) == 0, "零是合法的值。"
    assert _cache.get(3) == 7

with _check_cases.case("容量为一"):
    _tiny = LRUCache(1)
    _tiny.put(2, 4)
    _tiny.put(5, 1)
    assert _tiny.get(2) == -1 and _tiny.get(5) == 1
