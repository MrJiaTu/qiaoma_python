with _check_cases.case("基础示例"):
    events = []
    cc = ConfigCenter()
    cc.subscribe(lambda k, v: events.append((k, v)))
    cc.set("theme", "dark")
    cc.set("lang", "zh")
    assert events == [("theme", "dark"), ("lang", "zh")], f"订阅者要收到通知：{events}"
    assert cc.config == {"theme": "dark", "lang": "zh"}

with _check_cases.case("多个订阅者和更新"):
    _first, _second = [], []
    _settings = ConfigCenter()
    _settings.subscribe(lambda key, value: _first.append((key, value)))
    _settings.subscribe(lambda key, value: _second.append((key, value)))
    _settings.set("size", 2)
    _settings.set("size", 0)
    assert _first == _second == [("size", 2), ("size", 0)], "每次更新都要通知所有订阅者。"
    assert _settings.config == {"size": 0}
