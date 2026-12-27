import os
import shutil

class TempDir:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        os.makedirs(self.path)
        return self.path

    def __exit__(self, exc_type, exc, tb):
        shutil.rmtree(self.path)

with TempDir("tmp_build") as p:
    with open(os.path.join(p, "a.txt"), "w", encoding="utf-8") as f:
        f.write("x")
cleaned = not os.path.exists("tmp_build")
