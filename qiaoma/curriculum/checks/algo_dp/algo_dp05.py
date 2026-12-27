with _check_cases.case("比较组合"):
    assert knapsack([(2, 3), (3, 4), (4, 5)], 5) == 7, "比较不同组合的总价值。"
    assert knapsack([(3, 6), (2, 5), (2, 5)], 4) == 10, "单件最贵不一定使总价值最大。"
    assert knapsack([(4, 5), (3, 7), (2, 6), (1, 4)], 4) == 11, "最后一件物品也要考虑。"

with _check_cases.case("每件最多取一次"):
    assert knapsack([(2, 3)], 4) == 3, "只有一件物品，即使背包放得下两件，也只能拿一次。"
    assert knapsack([(2, 3), (2, 3)], 4) == 6, "两件相同的物品可以各拿一次。"

with _check_cases.case("没有可选物品"):
    assert knapsack([(1, 1)], 0) == 0, "容量为 0 时放不下有重量的物品。"
    assert knapsack([(5, 10)], 4) == 0, "不能放入超重物品。"
    assert knapsack([], 5) == 0, "没有物品时最大价值为 0。"
