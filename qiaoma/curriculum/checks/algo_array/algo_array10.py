with _check_cases.case("先买后卖"):
    for _prices, _profit in (
        ([7, 1, 5, 3, 6, 4], 5),
        ([9, 2, 4, 1, 3], 2),
        ([6, 2, 2, 7], 5),
        ([18000, 20000, 17000], 2000),
    ):
        assert max_profit(_prices) == _profit, "买价应来自此前的实际价格，不要预设价格上限。"

with _check_cases.case("无法获利"):
    for _prices in ([], [2], [7, 6, 4, 3, 1]):
        assert max_profit(_prices) == 0, "没有交易机会或价格一直下跌时返回 0。"

with _check_cases.case("长序列最后一天卖出"):
    _prices = list(range(400, 0, -1)) + [20]
    assert _check_linear(
        max_profit, (_prices,), "试试边走边记住最低价，避免枚举每对买卖日期。"
    ) == 19, "最后一天也可以卖出。"
