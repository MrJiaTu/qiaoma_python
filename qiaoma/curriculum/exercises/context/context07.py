# ============================================================
# 上下文管理器 07 · 临时目录上下文
# ============================================================
# 【场景】打包临时文件，用完整个目录要自动清理。
# 【任务】进入时创建并返回指定目录，异常或正常退出时都要清理。
# 【边界】只清理自己新建的目录，保留已有目录和文件。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
import os
import shutil

class TempDir:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        os.makedirs(self.path)
        return self.path

    def __exit__(self, exc_type, exc, tb):
        pass  # 没清理

with TempDir("tmp_build") as p:
    with open(os.path.join(p, "a.txt"), "w", encoding="utf-8") as f:
        f.write("x")
cleaned = not os.path.exists("tmp_build")
