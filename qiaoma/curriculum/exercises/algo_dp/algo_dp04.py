# ============================================================
# 递归回溯与入门DP 04 · 零钱兑换
# ============================================================
# 【题目】已知硬币面值，每种不限枚数。凑出目标金额最少用几枚？
# 【要求】实现 coin_change(coins, amount)，凑不出时返回 -1。
# 【示例】coin_change([1, 2, 5], 11) 返回 3，可用 5、5、1。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
def coin_change(coins, amount):
    dp = [float("inf")] * (amount + 1)
    dp[0] = 0
    for i in range(1, amount + 1):
        for coin in coins:
            if coin <= i:
                dp[i] = dp[i - coin]  # 没 +1 也没取 min
    return dp[amount] if dp[amount] != float("inf") else -1
