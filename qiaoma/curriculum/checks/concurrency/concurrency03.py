import threading as _threading

with _check_cases.case("两个窗口各抢 50 张"):
    assert tickets == 0, "开始有 100 张票，两个窗口各抢 50 张后应为 0。"

_lock_types = (type(_threading.Lock()), type(_threading.RLock()))


def _held(lock):
    return lock.locked() if hasattr(lock, "locked") else lock._is_owned()


class _Tickets(int):
    def __sub__(self, amount):
        _shared.intersection_update([lock for lock in _shared if _held(lock)])
        assert _shared, "每次扣票都要在同一把共享锁的保护下进行。"
        return _Tickets(int(self) - amount)

    def __add__(self, amount):
        return self - (-amount)


with _check_cases.case("用同一把锁扣票"):
    _shared = {obj for obj in globals().values() if isinstance(obj, _lock_types)}
    assert _shared, "请为两个抢票线程创建一把共享锁。"
    tickets = _Tickets(100)
    for _remaining in (50, 0):
        grab()
        assert isinstance(tickets, _Tickets) and tickets == _remaining, (
            "每次执行 grab 都应从当前余票中扣除 50 张。"
        )
        assert not any(_held(lock) for lock in _shared), "扣完票后要释放锁。"

with _check_cases.case("换一批余票"):
    tickets = 173
    grab()
    assert tickets == 123, "起始票数发生变化时，抢票次数仍然为 50 次。"
