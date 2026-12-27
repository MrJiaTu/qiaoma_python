with _check_cases.case("忽略首尾空白与大小写"):
    assert song_requests([" Rain ", "晴天", "RAIN"]) == {"rain": 2, "晴天": 1}, (
        "大小写不同的同一首歌要合并，结果中的英文字母统一小写。"
    )
    assert song_requests(["蓝天", "蓝天", "\t蓝天\n", "", "  "]) == {"蓝天": 3}, (
        "首尾空白不属于歌名，空白纸条不计票。"
    )

with _check_cases.case("保留内部空格"):
    assert song_requests(["A B", "ab", "a  b"]) == {"a b": 1, "ab": 1, "a  b": 1}, (
        "歌名中间的空格要完整保留，空格个数不同算不同的歌。"
    )

with _check_cases.case("空白点歌单"):
    assert song_requests(["", "\t"]) == {}, "只有空白纸条时返回空字典。"
    assert song_requests([]) == {}, "新一轮没有纸条时，不应保留上轮的点播结果。"
