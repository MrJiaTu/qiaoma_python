from concurrent.futures import ThreadPoolExecutor
from runpy import run_path
from unittest.mock import patch

_expected = ["图1", "图2", "图3", "图4", "图5"]
assert results == _expected, "请按编号顺序收集 5 张图的下载结果。"

# 记录线程池 map 实际返回给学员的结果，不依赖线程池变量名或运行耗时。
_original_map = ThreadPoolExecutor.map
_downloads = []


def _record(item):
    _downloads.append(item)
    return item


def _observe_map(pool, *args, **kwargs):
    return map(_record, _original_map(pool, *args, **kwargs))


with patch.object(ThreadPoolExecutor, "map", _observe_map):
    run_path("exercises/concurrency/concurrency09.py", run_name=__name__)

assert _downloads == _expected, "请用线程池的 map 下载 5 张图，并收集返回的结果。"
