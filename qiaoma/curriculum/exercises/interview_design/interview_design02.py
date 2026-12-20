# ============================================================
# 场景设计题 02 · 滑动窗口限流
# ============================================================
# 【场景】每个长度为 window 的滑动窗口内最多放行 limit 次请求。
# 【要求】实现 SlidingLimiter.allow(now)，按时间顺序处理请求。
#         只统计已放行的请求，恰好在 now - window 时放行的已过期。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
class SlidingLimiter:
    def __init__(self, limit, window):
        self.limit = limit
        self.window = window
        self.timestamps = []

    def allow(self, now):
        return len(self.timestamps) <= self.limit  # 没清理过期时间戳
