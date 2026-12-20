from pathlib import Path as _Path

for _name, _names in [
    ("原始名单", ["张三", "李四", "王五"]),
    ("单个学生", ["刘婷"]),
    ("同名学生", ["李敏", "周小雨", "李敏", "胡晓"]),
]:
    with _check_cases.case(_name):
        if _name != "原始名单":
            _check_cases.replay({"names": _names.copy()})
        assert _Path("stars.txt").read_text(encoding="utf-8").splitlines() == _names, (
            "每人单独占一行，保持名单顺序，同名学生也要保留。"
        )
