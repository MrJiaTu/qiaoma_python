import math as _math

_check_cases(
    "circumference",
    [
        ("标准跑道", None, 73 * _math.pi),
        ("单位半径", {"radius": 1}, 2 * _math.pi),
        ("小数半径", {"radius": 8.25}, 16.5 * _math.pi),
    ],
    "先导入 math 或单独导入 pi，用圆周率和半径计算 2πr。",
    tolerance=1e-6,
)
