import threading as _threading

with _check_cases.case("线程局部存储"):
    assert isinstance(local, _threading.local), "用 threading 模块为每个线程单独保存属性。"
    assert not hasattr(local, "user"), "工作线程的用户名不应出现在主线程。"

with _check_cases.case("两个用户"):
    assert seen == {"张三": "张三", "李四": "李四"}, "每个请求应读回自己的用户名。"

with _check_cases.case("新请求"):
    handle("王五")
    assert seen.get("王五") == "王五" and getattr(local, "user", None) == "王五", (
        "请让 handle 将传入的名字存入当前线程，再读出它。"
    )
