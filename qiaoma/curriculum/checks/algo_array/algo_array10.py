for _prices, _profit in (
    ([7, 1, 5, 3, 6, 4], 5),
    ([7, 6, 4, 3, 1], 0),
    ([2], 0),
    ([9, 2, 4, 1, 3], 2),
    ([6, 2, 2, 7], 5),
):
    assert max_profit(_prices) == _profit, "必须先买后卖，无法获利时返回 0。"

_prices = list(range(400, 0, -1)) + [20]
assert (
    _check_linear(
        max_profit, (_prices,), "试试边走边记住最低价，避免枚举每对买卖日期。"
    )
    == 19
), "最后一天也可以卖出。"
