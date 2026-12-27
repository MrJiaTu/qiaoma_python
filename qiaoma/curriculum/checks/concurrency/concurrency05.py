import threading as _threading

with _check_cases.case("下载结束"):
    assert active == 0 and 1 <= peak <= 2, "同时有 1 到 2 个连接，完成后活动数应清零。"


def _check_slots(expected):
    _limits = {obj for obj in globals().values() if isinstance(obj, _threading.Semaphore)}
    assert len(_limits) == 1, "请使用共享的 Semaphore 限制下载数量。"
    _limit = _limits.pop()
    _taken = 0
    try:
        while _taken <= expected and _limit.acquire(blocking=False):
            _taken += 1
        assert _taken == expected, "空闲时应有两个名额，整个下载期间应占用其中一个。"
    finally:
        for _ in range(_taken):
            _limit.release()


class _Active(int):
    def __add__(self, amount):
        _check_slots(1)
        _changes.append(amount)
        return _Active(int(self) + amount)

    def __sub__(self, amount):
        return self + (-amount)


with _check_cases.case("两份可用名额"):
    _check_slots(2)

with _check_cases.case("每次下载都要申请并归还"):
    for _index in (0, 4):
        _changes = []
        active = _Active(0)
        peak = 0
        download(_index)
        _check_slots(2)
        assert _changes == [1, -1] and active == 0 and peak == 1, (
            "每个下载任务都要占用名额、更新峰值，完成后再减少连接数并归还名额。"
        )
