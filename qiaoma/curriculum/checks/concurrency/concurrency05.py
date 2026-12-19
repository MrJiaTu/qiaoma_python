import threading as _threading

assert active == 0 and 1 <= peak <= 2, "下载中应有 1 到 2 个连接，完成后要清零。"
_limits = [obj for obj in globals().values() if isinstance(obj, _threading.Semaphore)]
assert len(_limits) == 1, "请使用共享的 Semaphore 限制下载数量。"
_limit = _limits[0]


def _check_slots(expected):
    # 用非阻塞获取探测剩余名额，避免依赖真实的线程调度顺序。
    message = "空闲时应有两个名额，整个下载期间应占用其中一个。"
    for _ in range(expected):
        assert _limit.acquire(blocking=False), message
    assert not _limit.acquire(blocking=False), message
    _limit.release(expected)


_changes = []


class _Active(int):
    def __add__(self, amount):
        _check_slots(1)
        _changes.append(amount)
        return _Active(int(self) + amount)

    def __sub__(self, amount):
        return self + (-amount)


_check_slots(2)
active = _Active(0)
peak = 0
download(0)
_check_slots(2)
assert _changes == [1, -1] and active == 0 and peak == 1, (
    "一次下载应先增加活动连接数并更新峰值，完成后再减少连接数。"
)
