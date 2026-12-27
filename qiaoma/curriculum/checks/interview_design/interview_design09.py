with _check_cases.case("基础示例"):
    lb = Leaderboard()
    lb.update("张三", 80)
    lb.update("李四", 95)
    lb.update("王五", 90)
    lb.update("李四", 99)
    assert lb.top_k(2) == ["李四", "王五"]
    assert lb.top_k(1) == ["李四"]
    lb.update("赵六", 90)
    assert lb.top_k(3) == ["李四", "王五", "赵六"], "同分按名字字典序"

with _check_cases.case("同分逆序与调低分数"):
    _other = Leaderboard()
    _other.update("C", 10)
    _other.update("B", 8)
    _other.update("A", 8)
    assert _other.top_k(2) == ["C", "A"], "同分按名字升序，不能依赖插入顺序。"
    _other.update("C", 7)
    assert _other.top_k(3) == ["A", "B", "C"], "更新应覆盖旧分数。"
