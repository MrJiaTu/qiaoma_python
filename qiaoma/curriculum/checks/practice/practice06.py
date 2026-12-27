with _check_cases.case("颜色分段"):
    assert light_runs("RRBR") == [("R", 2), ("B", 1), ("R", 1)], (
        "被蓝灯隔开的两段红灯不能合并。"
    )
    assert light_runs("G") == [("G", 1)], "单盏灯也要记为一段。"
    assert light_runs("AAAA") == [("A", 4)], "全部同色时只输出一段，并统计所有灯。"

with _check_cases.case("尾段和重复颜色"):
    assert light_runs("BGGRRR") == [("B", 1), ("G", 2), ("R", 3)], (
        "每次换色要重新计数，别遗漏末段。"
    )
    assert light_runs("GBG") == [("G", 1), ("B", 1), ("G", 1)], (
        "各段顺序应和灯串中的顺序一致。"
    )

with _check_cases.case("空灯串"):
    assert light_runs("") == [], "空灯串没有颜色段。"
