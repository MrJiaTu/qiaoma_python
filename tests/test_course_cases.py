"""从可运行的参考实现只改一个行为，验证分场景反馈与等价写法。"""

import pytest

from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import packaged_curriculum

ROOT = packaged_curriculum()
COURSE = load_manifest(ROOT)


def submit(key, before, after):
    ex = COURSE.exercise(key)
    code = reference_code(ex)
    assert before in code
    result = run_check(ROOT, ex, draft=code.replace(before, after))
    assert not result.internal_error, result.message
    return result


MISTAKES = [
    ("interview_basics05", "t = (1, [2, 3])", "t = [1, [2, 3]]"),
    ("interview_basics06", 'd = {[1, 2]: "值"}\n    ok = True', "ok = False"),
    (
        "interview_basics06",
        'd = {[1, 2]: "值"}\n    ok = True',
        "ok = not isinstance([1, 2], list)",
    ),
    ("interview_basics07", "省内存", "不会节省内存"),
    ("interview_basics07", "省内存", "并没有更省内存"),
    ("interview_basics07", "省内存", "内存占用不是更少"),
    ("interview_basics08", "只有一个线程", "不止一个线程"),
    ("interview_basics08", "只有一个线程", "并非只能有一个线程"),
    ("interview_basics08", "只有一个线程", "可以有二十一个线程"),
    ("interview_basics10", "result = f()", "result = 2"),
    ("interview_coding05", "if n < 0:", "if n == 1: return 1\n    if n < 0:"),
    (
        "interview_coding09",
        "if not needle:",
        "if not haystack: return -1\n    if not needle:",
    ),
    ("interview_design05", "self.stock = stock", "self.stock = min(stock, 4)"),
    (
        "interview_design06",
        "self.machine_id = machine_id",
        "self.machine_id = machine_id or 1",
    ),
    ("interview_design07", "self.bits[i] = True", "self.bits[i] = not self.bits[i]"),
    (
        "algo_stack02",
        "return self.mins[-1]",
        "return self.data[-1] if len(self.mins) == 1 else self.mins[-1]",
    ),
    ("algo_array03", "best = 0", "best = height[0] if len(height) == 1 else 0"),
    ("algo_array08", "return a", "return a.copy()"),
    ("algo_array08", "return a", "return a if b else a.copy()"),
    ("algo_array08", "return a", "if a and a[0] < 0:\n        a.sort()\n    return a"),
    ("algo_array10", 'lowest = float("inf")', "lowest = 10000"),
    (
        "algo_stack07",
        "while stack and nums[stack[-1]] < x:",
        "while stack and nums[stack[-1]] < x and x >= 0:",
    ),
    ("algo_stack08", "return count", "return count if len(nums) > 1 else 0"),
    (
        "algo_stack09",
        "result = []",
        "if k > len(nums): return [max(nums)]\n    result = []",
    ),
    ("algo_dp05", "for w, v in items:", "for w, v in items[:3]:"),
    ("algo_dp01", "return dp(n)", "return dp(n) if n != 3 else 3"),
    ("concurrency01", "t.join()", "t.join(timeout=0.1)"),
    ("concurrency02", "t.join()", "t.join(timeout=0.1)"),
    (
        "concurrency03",
        "for _ in range(50):",
        "for _ in range(50 if tickets <= 100 else 0):",
    ),
    ("concurrency05", "with sem:", "if _i:\n        return\n    with sem:"),
    ("concurrency06", "signal.wait()", "signal.wait(timeout=0.1)"),
    (
        "concurrency08",
        "cond.wait_for(lambda: ready)",
        "for _ in range(2):\n            if not ready:\n                cond.wait()",
    ),
    (
        "concurrency09",
        "results = list(pool.map(download, range(1, 6)))",
        "list(pool.map(download, range(1, 6)))\n    results = [download(n) for n in range(1, 6)]",
    ),
    (
        "async01",
        "result = asyncio.run(greet())",
        "asyncio.run(greet())\nresult = asyncio.run(greet())",
    ),
    ("async02", "meal = await cook()", "await cook()\n    meal = await cook()"),
    (
        "async03",
        'return await asyncio.gather(deliver("骑手A"), deliver("骑手B"))',
        'global peak\n    first = await deliver("骑手A")\n    second = await deliver("骑手B")\n    peak = 2\n    return [first, second]',
    ),
    (
        "async07",
        'events.append("锁箱")',
        'if exc_type is None:\n            events.append("锁箱")',
    ),
    ("async08", "return got", 'return ["A1", "A2", "B1"]'),
    ("context07", "os.makedirs(self.path)", "os.makedirs(self.path, exist_ok=True)"),
    ("dataclass08", "menu: Dict[str, float]", "menu: Dict[str, int]"),
    (
        "context01",
        'events.append("落锁")',
        'if exc_type is None:\n            events.append("落锁")',
    ),
    (
        "context02",
        'events.append("落锁")',
        'if exc_type:\n            events.append("落锁")',
    ),
    (
        "context03",
        "finally:",
        'except ValueError:\n        raise ValueError("替换了原异常")\n    finally:',
    ),
    ("context04", "self.closed = True", "self.closed = exc_type is None"),
    (
        "context05",
        'with suppress(FileNotFoundError):\n    os.remove("不存在的缓存.tmp")',
        'try:\n    with suppress(FileNotFoundError):\n        os.remove("不存在的缓存.tmp")\nexcept PermissionError:\n    pass',
    ),
    (
        "context07",
        "shutil.rmtree(self.path)",
        "if exc is None:\n            shutil.rmtree(self.path)",
    ),
    ("context09", "stack.callback(lock_bike, name)", "lock_bike(name)"),
    (
        "context10",
        'status = "空闲"',
        'if exc_type is None:\n            status = "空闲"',
    ),
    (
        "dataclass01",
        "@dataclass\nclass Order:\n    dish: str\n    price: float",
        "@dataclass(init=False)\nclass Order:\n    def __init__(self, dish, price):\n        self.dish = dish\n        self.price = price",
    ),
    (
        "dataclass02",
        "paid: bool = False",
        'paid: bool = False\n\n    def __post_init__(self):\n        self.dish = "麻辣烫"',
    ),
    (
        "dataclass03",
        "self.price + self.delivery_fee",
        "self.price + min(3, self.delivery_fee)",
    ),
    (
        "dataclass04",
        "price: float",
        "price: float\n\n    def __post_init__(self):\n        self.price = int(self.price)",
    ),
    (
        "dataclass05",
        "amount: float",
        'amount: float\n\n    def __post_init__(self):\n        object.__setattr__(self, "order_no", "DD001")',
    ),
    (
        "dataclass09",
        "if self.amount < 0:",
        "if self.amount < 0 or int(self.amount) != self.amount:",
    ),
    (
        "generators01",
        "page = 1\n    while page <= total:\n        yield page\n        page += 1",
        "yield from list(range(1, total + 1))",
    ),
    ("generators02", "(page - 1) * size", "(page - 1) * max(2, size)"),
    ("generators03", "range(months)", "range(min(months, 3))"),
    ("decorators01", "return wrapper", "wrapper()\n    return lambda: None"),
    ("decorators02", "return func()", 'return "李雷的资料"'),
    (
        "decorators03",
        "func(*args, **kwargs) * 2",
        "func(*args, **kwargs) + func(*args, **kwargs)",
    ),
    ("decorators04", "if count > 2", "if 2 < count <= 4"),
    ("decorators07", "return wrapper", 'wrapper.__name__ = "pay"\n    return wrapper'),
    ("decorators08", "return cache[key]", "return 0"),
    (
        "decorators09",
        "@auth\n@log\ndef order():",
        'def order():\n    steps.extend(["auth", "log"])',
    ),
    (
        "decorators10",
        "return self.func(*args, **kwargs)",
        "self.func(*args, **kwargs)\n        return self.func(*args, **kwargs)",
    ),
    ("closures01", "price * rate", "price * (rate or 1)"),
    ("closures02", "price >= threshold", "price >= threshold and price >= off * 5"),
    ("closures03", 'f"T{seq}"', 'f"T{seq % 4}"'),
    ("closures07", "for f in funcs:", "while funcs:\n            f = funcs.pop(0)"),
    ("closures08", "ranking = sorted(goods,", "ranking = sorted(goods[:4],"),
    ("closures10", "return len(history)", "return min(4, len(history))"),
]


@pytest.mark.parametrize("key,before,after", MISTAKES, ids=[m[0] for m in MISTAKES])
def test_incomplete_answers_show_the_failing_scenario(key, before, after):
    result = submit(key, before, after)
    assert not result.passed and result.counts_as_attempt, result.message
    assert "检查未通过" in result.message, result.message
    assert any(c.passed for c in result.cases), result.message
    assert any(not c.passed for c in result.cases), result.message


ALTERNATIVES = [
    ("interview_basics06", "[1, 2]", "list((1, 2))"),
    (
        "interview_basics06",
        'd = {[1, 2]: "值"}',
        'key = [1]\n    key.append(2)\n    d = {}\n    d[key] = "值"',
    ),
    ("interview_basics07", "省内存", "不必把所有数据载入内存"),
    ("interview_basics07", "省内存", "按需生成，无需将全部结果同时放入内存"),
    ("interview_basics07", "省内存", "降低峰值内存占用"),
    ("interview_basics08", "只有一个线程", "至多有 1 个 Python 线程"),
    ("interview_basics08", "只有一个线程", "仅允许单个线程"),
    ("interview_coding05", "x *= x", "x = x * x"),
    (
        "interview_coding09",
        "if haystack[i:i + len(needle)] == needle:",
        "if all(haystack[i+j] == c for j, c in enumerate(needle)):",
    ),
    (
        "algo_array03",
        "if height[left] < height[right]:",
        "if height[left] <= height[right]:",
    ),
    ("algo_array08", "a[i] > b[j]", "a[i] >= b[j]"),
    ("algo_stack09", "nums[dq[-1]] < x", "nums[dq[-1]] <= x"),
    (
        "algo_dp05",
        "for c in range(capacity, w - 1, -1):",
        "for c in reversed(range(w, capacity + 1)):",
    ),
    ("concurrency01", "t.join()", "getattr(t, 'join')()"),
    ("concurrency01", "t.join()", "t.join(0.001)\nif t.is_alive():\n    t.join()"),
    (
        "concurrency02",
        "for t in threads:\n    t.join()",
        "for t in reversed(threads):\n    t.join()",
    ),
    ("concurrency03", "threading.Lock()", "threading.RLock()"),
    ("concurrency05", "threading.Semaphore(2)", "threading.BoundedSemaphore(2)"),
    ("concurrency06", "signal.wait()", "while not signal.wait(0.5):\n        pass"),
    ("concurrency08", "cond.notify()", "cond.notify_all()"),
    (
        "concurrency09",
        "results = list(pool.map(download, range(1, 6)))",
        "results = [item for item in pool.map(download, (1, 2, 3, 4, 5))]",
    ),
    ("async02", "meal = await cook()", "meal = await asyncio.create_task(cook())"),
    (
        "async03",
        'return await asyncio.gather(deliver("骑手A"), deliver("骑手B"))',
        'jobs = [asyncio.create_task(deliver(name)) for name in ("骑手A", "骑手B")]\n    return [await job for job in jobs]',
    ),
    (
        "async06",
        "order = []\n    for coro in asyncio.as_completed(jobs):\n        order.append(await coro)\n    return order",
        "return [await job for job in asyncio.as_completed(jobs)]",
    ),
    ("async08", "got.extend(batch)", "got += list(batch)"),
    (
        "context02",
        'events.append("落锁")',
        'events.append("落锁")\n        return False',
    ),
    ("context04", "self.closed = True", "setattr(self, 'closed', True)"),
    (
        "context09",
        "stack.callback(lock_bike, name)",
        "stack.callback(lambda bike=name: lock_bike(bike))",
    ),
    ("dataclass01", "@dataclass", "@dataclass(slots=True)"),
    ("dataclass05", "frozen=True", "frozen=True, slots=True"),
    (
        "dataclass08",
        "from typing import Dict",
        "from __future__ import annotations\nfrom typing import Dict",
    ),
    (
        "generators01",
        "page = 1\n    while page <= total:\n        yield page\n        page += 1",
        "yield from range(1, total + 1)",
    ),
    (
        "generators03",
        "for _ in range(months):\n        yield per",
        "yield from (per for i in range(months))",
    ),
    (
        "decorators08",
        "cache = {}\n    def wrapper(key):\n        if key not in cache:\n            cache[key] = func(key)\n        return cache[key]\n    return wrapper",
        "from functools import lru_cache\n    return lru_cache(maxsize=None)(func)",
    ),
    (
        "decorators09",
        '@auth\n@log\ndef order():\n    steps.append("order")',
        'def order():\n    steps.append("order")\n\norder = auth(log(order))',
    ),
    (
        "closures07",
        "for f in funcs:\n            price = f(price)\n        return price",
        "from functools import reduce\n        return reduce(lambda p, f: f(p), funcs, price)",
    ),
]


@pytest.mark.parametrize(
    "key,before,after", ALTERNATIVES, ids=[m[0] for m in ALTERNATIVES]
)
def test_other_valid_implementations_pass_all_scenarios(key, before, after):
    result = submit(key, before, after)
    assert result.passed, result.message
    assert result.cases and all(case.passed for case in result.cases)


def test_absolute_difference_cannot_be_negative():
    from runpy import run_path

    code = ROOT / "solutions/algo_stack/algo_stack10.py"
    assert run_path(str(code))["has_pair_with_diff"]([1, 3], -2) is False


def test_negative_distance_does_not_match_a_positive_difference():
    ex = COURSE.exercise("algo_stack10")
    draft = (
        reference_code(ex)
        + "\n\n_original = has_pair_with_diff\ndef has_pair_with_diff(nums, k):\n    return _original(nums, abs(k))"
    )
    result = run_check(ROOT, ex, draft=draft)
    assert not result.passed and "负" in result.message
    assert any(case.passed for case in result.cases)
