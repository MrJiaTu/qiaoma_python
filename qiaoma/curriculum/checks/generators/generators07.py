from inspect import isgenerator as _isgenerator

with _check_cases.case("依次合并两份菜单"):
    assert result == ["盖饭", "面条", "火锅", "烧烤"], "请逐个产出菜名。"
    assert list(all_dishes(["鲈鱼"], ["米饭"])) == ["鲈鱼", "米饭"], (
        "按传入的两个菜单依次产出。"
    )

with _check_cases.case("空菜单与重复菜名"):
    _menu = all_dishes([], ["豆浆", "豆浆"])
    assert _isgenerator(_menu), "请用生成器逐个交出菜名。"
    assert list(_menu) == ["豆浆", "豆浆"] and list(all_dishes([], [])) == [], (
        "某份菜单为空时仍需完整保留另一份菜单。"
    )

with _check_cases.case("按需读取菜单"):
    _seen = []

    def _later():
        _seen.append(True)
        yield "晚粥"

    _stream = all_dishes(iter(["午饭"]), _later())
    assert next(_stream, None) == "午饭" and not _seen, (
        "第一道菜还没交出时，不必提前读入晚餐菜单。"
    )
    assert list(_stream) == ["晚粥"], "第一份菜单结束后要继续读取第二份。"
