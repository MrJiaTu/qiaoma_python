# ============================================================
# 迭代器与生成器 06 · 自定义迭代器类
# ============================================================
# 【场景】倒计时迭代器：从 n 数到 1。
# 【任务】修复 __next__ 的前进与终止逻辑。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
class Countdown:
    def __init__(self, n):
        self.n = n

    def __iter__(self):
        return self

    def __next__(self):
        if self.n <= 0:
            raise StopIteration
        value = self.n
        self.n -= 2  # 倒计时漏掉了一些数字
        return value

result = list(Countdown(3))
