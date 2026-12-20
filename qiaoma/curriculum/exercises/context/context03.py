# ============================================================
# 上下文管理器 03 · contextmanager 生成器版
# ============================================================
# 【场景】进入工作会话时记录“开工”，离开时记录“收工”。
# 【任务】实现 work_session 生成器，把事件依次追加到 events。
# 【示例】正常执行时顺序为“开工”“干活”“收工”。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
from contextlib import contextmanager

events = []

@contextmanager
def work_session():
    events.append("开工")
    # 少了 yield 和收尾

with work_session():
    events.append("干活")
