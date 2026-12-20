from math import gcd as _gcd
from unittest.mock import patch as _patch

with _check_cases.case("每份数量"):
    assert share == 6, "求能同时整除 12 和 18 的最大整数。"

with _check_cases.case("更换礼盒"):
    # 题面直接调用 gcd(12, 18)。换一组礼盒数量确认结果来自函数调用。
    def _new_boxes(*counts):
        assert sorted(counts) == [12, 18], "将两种礼盒的数量传给 math.gcd。"
        return _gcd(12, 20)

    with _patch("math.gcd", _new_boxes):
        assert _check_cases.replay()["share"] == 4, "请直接使用 math.gcd 的返回值。"
