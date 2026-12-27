with _check_cases.case("未登录时拦截"):
    assert result == "请先登录", "未登录时请提示用户先登录。"
    logged_in = False
    _called = []
    assert login_required(lambda: _called.append(True))() == "请先登录" and not _called, (
        "未登录不能执行被装饰的函数。"
    )

with _check_cases.case("登录后访问"):
    logged_in = True
    assert profile() == "李雷的资料", "在调用时检查登录状态，允许已登录用户访问。"

with _check_cases.case("登录再退出"):
    logged_in = False
    _calls = []
    _other = login_required(lambda: _calls.append(1) or "我的订单")
    logged_in = True
    assert _other() == "我的订单" and _calls == [1], "登录后应调用传入的函数一次并返回其实际结果。"
    logged_in = False
    assert _other() == "请先登录" and _calls == [1], "退出登录后应重新拦截。"
