# ============================================================
# 上下文管理器 08 · closing 关闭老接口
# ============================================================
# 【场景】旧版爬虫提供 close()，但本身不支持 with 语句。
# 【任务】用 contextlib.closing 包装 spider，保证退出时调用 close。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
from contextlib import closing

class OldSpider:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True

spider = OldSpider()
spider.close  # 引用了但没调用，也没用 with
