import threading as _threading

assert tickets == 0, f"两线程各抢 50 张后应为 0：{tickets}"

# 用可观测的票数再试两次，检查扣票瞬间是否一直持有同一把共享锁。
_lock_types = (type(_threading.Lock()), type(_threading.RLock()))
_shared = {obj for obj in globals().values() if isinstance(obj, _lock_types)}
assert _shared, "请为两个抢票线程创建一把共享锁。"


def _held(lock):
    return lock.locked() if hasattr(lock, "locked") else lock._is_owned()


class _Tickets(int):
    def __sub__(self, amount):
        _shared.intersection_update([lock for lock in _shared if _held(lock)])
        assert _shared, "每次扣票都要在同一把共享锁的保护下进行。"
        return _Tickets(int(self) - amount)

    def __add__(self, amount):
        return self - (-amount)


tickets = _Tickets(100)
for _remaining in (50, 0):
    grab()
    assert isinstance(tickets, _Tickets) and tickets == _remaining, (
        "每次执行 grab 都应从当前余票中扣除 50 张。"
    )
    assert not any(_held(lock) for lock in _shared), "扣完票后要释放锁。"
