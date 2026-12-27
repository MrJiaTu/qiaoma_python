def _check_organizer():
    with _check_cases.case("1 · 识别扩展名"):
        for name in ("图.JpG", "相册.jpeg", "猫.1.PNG"):
            assert folder_for(name) == "图片", "第 1 步 · 图片扩展名不区分大小写。"
        for name in ("手册.PDF", "周报.docx", "日程.txt"):
            assert folder_for(name) == "文档", "第 1 步 · 将三种文档格式归入文档目录。"
        for name in ("jpg", "报告.txt.zip", "readme"):
            assert folder_for(name) == "其他", (
                "第 1 步 · 根据最后一个点取扩展名，无扩展名归入其他。"
            )

    with _check_cases.case("2 · 查找空闲编号"):
        taken = {"书.v2.PDF", "书.v2_1.PDF", "书.v2_3.PDF"}
        before = taken.copy()
        assert available_name("书.v2.PDF", taken) == "书.v2_2.PDF", (
            "第 2 步 · 保留多个点和原扩展名，从 1 开始取第一个空闲编号。"
        )
        assert available_name("书.v2.pdf", taken) == "书.v2.pdf", (
            "第 2 步 · 判断重名时区分大小写，原名可用就不添加编号。"
        )
        assert available_name("周记", {"周记"}) == "周记_1", (
            "第 2 步 · 没有扩展名时直接在末尾加编号。"
        )
        assert taken == before, "第 2 步 · 查询空闲文件名时请保留原集合。"

    with _check_cases.case("3 · 生成整理计划"):
        names = ["A.jpg", "报告.TXT", "A_1.jpg", "报告.TXT", "周记"]
        original = names.copy()
        existing = {"图片": {"A.jpg", "周记"}, "其他": {"周记"}}
        snapshot = {folder: files.copy() for folder, files in existing.items()}
        assert plan_files(names, existing) == [
            "图片/A_1.jpg",
            "文档/报告.TXT",
            "图片/A_1_1.jpg",
            "文档/报告_1.TXT",
            "其他/周记_1",
        ], "第 3 步 · 按输入顺序处理，把每个新名字登记到对应目录，后续文件也需避开。"
        assert existing == snapshot and names == original, (
            "第 3 步 · 先复制目录中的集合，避免改变原数据。"
        )
        assert plan_files(["周记", "图.png"], {"文档": {"周记", "图.png"}}) == [
            "其他/周记",
            "图片/图.png",
        ], "第 3 步 · 只检查目标目录中的重名文件，缺失目录视为空。"
        assert plan_files([], {}) == [], "第 3 步 · 没有待整理文件时，返回空列表。"


_check_organizer()
