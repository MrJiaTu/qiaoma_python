from concurrent.futures import ThreadPoolExecutor as _Pool
from threading import current_thread as _current, main_thread as _main
from unittest.mock import patch as _patch

_expected = ["图1", "图2", "图3", "图4", "图5"]
with _check_cases.case("五张图片按序返回"):
    assert results == _expected, "请按输入编号顺序收集 5 张图的下载结果。"

_original_map = _Pool.map
_downloads = []


def _record(item):
    _downloads.append(item)
    return "下载完成 · " + item


def _observe_map(pool, *args, **kwargs):
    # 在退出线程池前提交任务，允许在 with 块外消费返回的迭代器。
    return map(_record, _original_map(pool, *args, **kwargs))


with _check_cases.case("收集 map 的实际结果"):
    with _patch.object(_Pool, "map", _observe_map):
        _trial = _check_cases.replay()
    assert _downloads == _expected, "请用线程池的 map 下载 5 张图并收集返回值。"
    assert _trial["results"] == ["下载完成 · " + name for name in _expected], (
        "results 应来自线程池返回的结果，不要再次在主线程下载。"
    )

with _check_cases.case("只在工作线程下载"):
    _visits = []

    def _download(n):
        _visits.append((n, _current() is _main()))
        return f"图{n}"

    _check_cases.replay({"download": _download})
    assert sorted(_visits) == [(i, False) for i in range(1, 6)], (
        "每张图片都应由线程池中的工作线程下载一次。"
    )
