with _check_cases.case("多核执行纯 Python 计算"):
    assert choice == "process", "题设启用了 GIL。让不同进程各自执行密集计算。"
