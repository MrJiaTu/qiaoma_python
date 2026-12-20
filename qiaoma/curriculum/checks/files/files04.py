_check_cases("count", [("三次打卡", None, 3)], "每一行只计一条记录。")
for _name, _data, _expected in [
    ("空记录", "", 0),
    ("末行无换行", "张小明\n周林", 2),
    ("同名记录", "刘敏\n刘敏\n陈梦\n陈梦\n", 4),
]:
    with _check_cases.case(_name):
        assert _check_cases.replay_file("checkin.txt", _data)["count"] == _expected, (
            "请数文件里的行数，最后一行没有换行符时也算一条。"
        )
