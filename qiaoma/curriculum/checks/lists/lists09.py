_check_cases(
    "votes_a",
    [
        ("混合投票", None, 3),
        ("无人投 A", {"votes": ["B", "C"]}, 0),
        ("全投 A", {"votes": ["A", "A"]}, 2),
    ],
    "统计 votes 中 A 出现的总次数。没有 A 时应为零。",
)
