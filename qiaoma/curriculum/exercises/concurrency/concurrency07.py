# ============================================================
# 线程与进程 07 · 线程局部数据
# ============================================================
# 【场景】每个请求线程有自己的用户，用 threading.local 隔离。
# 【任务】阅读题。预测两个线程运行后 seen 的内容，说明为什么用户名互不干扰。
# 【完成】想好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
import threading

local = threading.local()
seen = {}

def handle(name):
    local.user = name
    seen[name] = local.user

t1 = threading.Thread(target=handle, args=("张三",))
t2 = threading.Thread(target=handle, args=("李四",))
t1.start(); t2.start(); t1.join(); t2.join()
