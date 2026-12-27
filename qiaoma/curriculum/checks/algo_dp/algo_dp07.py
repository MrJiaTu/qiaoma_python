from itertools import permutations as _permutations

for _label, _sample in (
    ("三项全排列", [1, 2, 3]),
    ("单个元素", [1]),
    ("零与负数", [0, -3, 8, 2]),
):
    with _check_cases.case(_label):
        _wanted = sorted(_permutations(_sample))
        _actual = permute(_sample.copy())
        assert sorted(map(tuple, _actual)) == _wanted, (
            "每个排列都应使用传入的元素，各用一次。检查是否保存了路径副本、是否撤销了选择。"
        )
