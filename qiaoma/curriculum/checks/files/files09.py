_check_cases(
    "names", [("报名名单", None, ["王芳", "刘强"])], "每行去掉换行符，保留姓名。"
)
for _name, _data, _expected in [
    ("末行无换行", "吴强\n李敏\n张小明", ["吴强", "李敏", "张小明"]),
    ("同名报名", "刘莹\n刘莹\n", ["刘莹", "刘莹"]),
    ("空文件", "", []),
]:
    with _check_cases.case(_name):
        assert _check_cases.replay_file("signup.txt", _data)["names"] == _expected, (
            "逐行剥去换行符，无换行符的末行要保留完整姓名。"
        )
