# ============================================================
# 线程与进程 07 · 线程局部数据
# ============================================================
# 【场景】每个请求线程用 threading.local 保存自己的用户。
# 【任务】修改 local 的初始化，让两个线程分别保存自己的名字。
# 【思考】即使示例恰好得到正确的 seen，共享同一属性会有什么风险？
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
import threading
from types import SimpleNamespace

local = SimpleNamespace()  # 目前所有线程共享一份数据
seen = {}

def handle(name):
    local.user = name
    seen[name] = local.user

t1 = threading.Thread(target=handle, args=("张三",))
t2 = threading.Thread(target=handle, args=("李四",))
t1.start(); t2.start(); t1.join(); t2.join()
