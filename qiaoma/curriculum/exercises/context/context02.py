# ============================================================
# 上下文管理器 02 · 异常也会收尾
# ============================================================
# 【场景】就算骑行中报错，锁也必须落上。
# 【任务】让 __exit__ 将“落锁”记入 events，由外层捕获异常。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
events = []

class BikeLock:
    def __enter__(self):
        events.append("开锁")
        return self

    def __exit__(self, exc_type, exc, tb):
        pass  # 没落锁

try:
    with BikeLock():
        raise ValueError("摔车了")
except ValueError:
    pass
