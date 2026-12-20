# ============================================================
# 装饰器 06 · 带参装饰器
# ============================================================
# 【场景】抢票接口偶尔抛出异常，@retry(3) 表示总共最多尝试三次。
# 【任务】实现 retry。成功就返回结果，最后一次失败时重新抛出异常。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
def retry(times):
    def decorator(func):
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)  # 没有重试
        return wrapper
    return decorator

attempts = []

@retry(3)
def unstable():
    attempts.append(1)
    if len(attempts) < 3:
        raise ConnectionError("网络抖动")
    return "成功"

result = unstable()
