# ============================================================
# 数组与字符串双指针 04 · 三数之和
# ============================================================
# 【题目】找出和为 0 的所有三元组，不能重复使用同一位置。
# 【要求】three_sum(nums) 用排序和双指针去重。组内升序，组间按
#         字典序升序排列。
# 【示例】[-1, 0, 1, 2, -1, -4] 得到 [[-1, -1, 2], [-1, 0, 1]]。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
def three_sum(nums):
    result = []
    nums.sort()
    for i in range(len(nums) - 2):
        left, right = i + 1, len(nums) - 1
        while left < right:
            total = nums[i] + nums[left] + nums[right]
            if total == 0:
                result.append([nums[i], nums[left], nums[right]])
                left += 1
                right -= 1
            elif total < 0:
                left += 1
            else:
                right -= 1
    return result  # 没有去重
