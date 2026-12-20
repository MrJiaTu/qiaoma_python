# ============================================================
# 线程与进程 07 · 线程局部数据
# ============================================================
# 【场景】每个请求线程用 threading.local 保存自己的用户。
# 【任务】阅读题。预测两个线程完成后 seen 的内容。
# 【思考】为什么同一个 local.user 能在两个线程中保存不同的名字？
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
