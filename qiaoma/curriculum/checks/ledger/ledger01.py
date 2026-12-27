def _check_ledger():
    entries = [
        ("2025-12-31", "电影", -2000),
        ("2026-01-31", "交通", -1050),
        ("2026-01-01", "餐饮", -500),
        ("2026-01-05", "交通", 100),
        ("2026-01-05", "餐饮", -355),
        ("2026-01-08", "兼职", 400),
        ("2026-01-11", "图书", -1900),
        ("2026-01-12", "赠品", 0),
        ("2026-02-01", "兼职", 8000),
        ("2025-01-01", "餐饮", -300),
    ]
    original = entries.copy()
    month = "2026-01"
    with _check_cases.case("1 · 当月收支"):
        assert monthly_totals(entries, month) == (500, 3805, -3305), (
            "第 1 步 · 分别累加当月收入和支出。支出用正数，结余可为负。"
        )
        assert monthly_totals(entries, "2026-02") == (8000, 0, 8000), (
            "第 1 步 · 只统计指定月份，只有收入时结余等于收入。"
        )
        assert monthly_totals([], month) == (0, 0, 0), "第 1 步 · 空账本的三项金额都是零。"
        assert entries == original, "请保留输入的流水顺序。"

    with _check_cases.case("2 · 分类统计"):
        entries = original.copy()
        assert spending_by_category(entries, month) == {
            "交通": 1050,
            "餐饮": 855,
            "图书": 1900,
        }, "第 2 步 · 同类支出要累加，收入和零金额不能计入消费。"
        assert spending_by_category(entries, "2026-02") == {}, (
            "第 2 步 · 当月没有支出时应返回空字典。"
        )
        assert entries == original, "请保留输入的流水顺序。"

    with _check_cases.case("3 · 预算和排序"):
        entries = original.copy()
        limits = {"餐饮": 755, "交通": 950, "图书": 1600, "住宿": 500}
        before = limits.copy()
        assert over_budget(entries, month, limits) == [
            ("图书", 300),
            ("交通", 100),
            ("餐饮", 100),
        ], "第 3 步 · 排序依据是超支额，金额相同再按类别名升序排列。"
        assert over_budget(entries, month, {"图书": 1900, "餐饮": 0}) == [("餐饮", 855)], (
            "第 3 步 · 区分零预算、没有预算、刚好用完预算。"
        )
        assert over_budget(entries, "2026-02", limits) == [], (
            "第 3 步 · 月份中没有超支时，应返回空列表。"
        )
        assert entries == original and limits == before, "请保留原流水顺序和预算内容。"


_check_ledger()
