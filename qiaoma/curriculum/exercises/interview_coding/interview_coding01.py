# ============================================================
# 大厂高频手撕题 01 · LRU 缓存
# ============================================================
# 【题目】设计容量为 capacity 的 LRU 缓存。get 未命中返回 -1。
# 【规则】读取命中、写入或更新时都将该键标为最近使用。
#         超过容量时淘汰最久未使用的键。
# 【要求】用保序字典实现 LRUCache 的 get 和 put。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = {}

    def get(self, key):
        return self.cache.get(key, -1)  # 命中没提升新鲜度

    def put(self, key, value):
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            self.cache.popitem()  # 没淘汰最久未用
