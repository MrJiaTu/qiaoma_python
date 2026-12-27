def _check_grades():
    scores = {
        "冬": (100, 100, 100),
        "安": (None, 50, 99),
        "丙": (60, 70, 80),
        "乙": (0, 0, 0),
        "丁": (90, 60, 60),
    }
    original = scores.copy()
    with _check_cases.case("1 · 总分与缺考"):
        assert student_total((72, 85, 91)) == 248, "第 1 步 · 返回三科成绩之和。"
        assert student_total((0, 0, 0)) == 0, "第 1 步 · 零分和缺考不同。"
        assert student_total((80, None, 90)) is None, "第 1 步 · 缺考时不计算总分。"

    with _check_cases.case("2 · 并列排名"):
        assert rank_class(scores) == [
            (1, "冬", 300),
            (2, "丁", 210),
            (2, "丙", 210),
            (4, "乙", 0),
        ], "第 2 步 · 只排除缺考同学。总分降序，同分按姓名升序，并列第二后是第四。"
        assert rank_class({"明": (80, 75, 60), "光": (85, 60, 70)}) == [
            (1, "光", 215),
            (1, "明", 215),
        ], "第 2 步 · 总分相同的同学应当并列。"
        assert rank_class({}) == [], "第 2 步 · 空班级的排名表应是空列表。"
        assert scores == original, "请保留输入的学生及各科成绩。"

    with _check_cases.case("3 · 分科补考"):
        scores = original.copy()
        assert makeup_lists(scores) == {
            "语文": ["乙", "安"],
            "数学": ["乙", "安"],
            "英语": ["乙"],
        }, "第 3 步 · 每科单独判断缺考和不及格，60 分无须补考。名单按姓名排序。"
        absent = {"林": (70, 60, None), "乐": (60, 100, 59)}
        assert makeup_lists(absent) == {"语文": [], "数学": [], "英语": ["乐", "林"]}, (
            "第 3 步 · 缺考也要参加该科补考，没有补考的科目保留空列表。"
        )
        assert makeup_lists({}) == {"语文": [], "数学": [], "英语": []}, (
            "第 3 步 · 空班级也需要返回三份名单。"
        )
        assert scores == original, "请保留输入的学生及各科成绩。"


_check_grades()
