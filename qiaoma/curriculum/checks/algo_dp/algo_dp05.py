assert knapsack([(2, 3), (3, 4), (4, 5)], 5) == 7
assert knapsack([(1, 1)], 0) == 0
assert knapsack([(5, 10)], 4) == 0
assert knapsack([(2, 3)], 4) == 3, "只有一件物品，即使背包放得下两件，也只能拿一次。"
assert knapsack([(2, 3), (2, 3)], 4) == 6, "重量、价值都相同的两件物品可以各拿一次。"
assert knapsack([(3, 6), (2, 5), (2, 5)], 4) == 10, "比较不同物品组合的总价值。"
assert knapsack([], 5) == 0, "没有物品时最大价值为 0。"
