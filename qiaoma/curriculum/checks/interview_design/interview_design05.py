import threading as _threading

_lock_types = (type(_threading.Lock()), type(_threading.RLock()))


def _held(lock):
    return lock.locked() if hasattr(lock, "locked") else lock._is_owned()


class _Inventory(Inventory):
    # 观察 buy 期间的库存读写，避免靠线程竞速复现超卖。
    _checking = False

    def _check_lock(self):
        if self._checking:
            self._locks.intersection_update(
                [lock for lock in self._locks if _held(lock)]
            )
            assert self._locks, "判断库存和扣减库存都必须在同一把锁内完成。"

    @property
    def stock(self):
        self._check_lock()
        return self._value

    @stock.setter
    def stock(self, value):
        self._check_lock()
        self._value = value


with _check_cases.case("库存按传入值初始化"):
    _full = Inventory(100)
    assert _full.stock == 100, "库存初始值应来自传入的数量。"
    assert _full.buy() is True and _full.stock == 99, "成功一次只扣一件。"

with _check_cases.case("零库存"):
    _empty = Inventory(0)
    assert _empty.buy() is False and _empty.stock == 0, "售罄后不能继续扣减。"

with _check_cases.case("同一把锁保护读写"):
    for _initial in (0, 1, 4):
        _inv = _Inventory(_initial)
        _attrs = [*vars(_inv).values(), *vars(Inventory).values()]
        _inv._locks = {obj for obj in _attrs if isinstance(obj, _lock_types)}
        for _index in range(_initial + 2):
            _inv._checking = True
            _result = _inv.buy()
            _inv._checking = False
            assert _result is (_index < _initial), "有库存返回 True，售罄后返回 False。"
            assert _inv.stock == max(_initial - _index - 1, 0), (
                "成功一次只扣一件，不能超卖。"
            )
            assert not any(_held(lock) for lock in _inv._locks), "buy 返回前要释放锁。"
