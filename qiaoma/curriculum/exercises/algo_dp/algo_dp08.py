# ============================================================
# 递归回溯与入门DP 08 · 组合总和
# ============================================================
# 【题目】从互不重复的正整数中选数求和，每个数可重复使用。
# 【要求】combination_sum(candidates, target) 返回所有和为 target
#         的组合。顺序不限，相同的一组数只列一次。
# 【示例】[2, 3, 6, 7] 中和为 7 的组合为 [[2, 2, 3], [7]]。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
def combination_sum(candidates, target):
    result = []

    def backtrack(start, path, remain):
        if remain == 0:
            result.append(list(path))
            return
        for i in range(start, len(candidates)):
            c = candidates[i]
            if c > remain:
                continue
            path.append(c)
            backtrack(i + 1, path, remain - c)  # 可重复用，start 不该加一
            path.pop()

    backtrack(0, [], target)
    return result
