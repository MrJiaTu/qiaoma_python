"""用少量边界变动和替代实现验证题意，避免把特定源码写法当成答案。"""

import pytest

from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import packaged_curriculum

ROOT = packaged_curriculum()
COURSE = load_manifest(ROOT)


def submit(key, code):
    result = run_check(ROOT, COURSE.exercise(key), draft=code)
    assert result.counts_as_attempt, result.message
    assert not result.message.startswith(("执行超时", "程序提前退出"))
    return result


@pytest.mark.parametrize(
    ("key", "old", "new"),
    [
        ("algo_tree07", "node.val <= low", "node.val < low"),
        ("algo_sort06", "target <= nums[right]", "target < nums[right]"),
        ("algo_sort08", "if x < 2:", "if x <= 2:"),
        ("interview_basics10", "return 1", "return None"),
        ("interview_basics10", "return 1", "return 2"),
    ],
)
def test_small_changes_that_break_the_task(key, old, new):
    solution = reference_code(COURSE.exercise(key))
    assert old in solution
    result = submit(key, solution.replace(old, new))
    assert not result.passed and "检查未通过" in result.message, result.message


@pytest.mark.parametrize(
    ("key", "code"),
    [
        ("algo_sort01", "def bubble_sort(nums): return sorted(nums)"),
        ("algo_sort02", "def quick_sort(nums): nums.sort(); return nums"),
        ("algo_sort03", "def merge_sort(nums): return sorted(nums)"),
        ("algo_sort04", "def binary_search(a, x): return a.index(x) if x in a else -1"),
        (
            "algo_sort05",
            "def lower_bound(a, x): return next((i for i,v in enumerate(a) if v>=x), -1)",
        ),
        (
            "algo_sort06",
            "def search(a, x):\n    for i,v in enumerate(a):\n        if v==x: return i\n    return -1",
        ),
        ("algo_sort07", "def find_peak(a): return a.index(max(a))"),
        ("algo_sort08", "import math\ndef my_sqrt(x): return int(math.sqrt(x))"),
        ("algo_sort10", "def age_sort(ages): return sorted(ages)"),
    ],
)
def test_incompatible_algorithms_are_detected(key, code):
    result = submit(key, code)
    assert not result.passed and "检查未通过" in result.message, result.message


@pytest.mark.parametrize(
    ("key", "code"),
    [
        (
            "algo_sort04",
            """from bisect import bisect_left
def binary_search(nums, target):
    i = bisect_left(nums, target)
    return i if i < len(nums) and nums[i] == target else -1
""",
        ),
        (
            "algo_sort05",
            """from bisect import bisect_left
def lower_bound(nums, target):
    i = bisect_left(nums, target)
    return i if i < len(nums) else -1
""",
        ),
        (
            "algo_sort06",
            """from bisect import bisect_left
def search(a, x):
    if not a: return -1
    i, j = 0, len(a) - 1
    while i < j:
        m = (i+j)//2
        if a[m] > a[j]: i = m + 1
        else: j = m
    p = bisect_left(a, x, 0, i) if i and x >= a[0] else bisect_left(a, x, i)
    return p if p < len(a) and a[p] == x else -1
""",
        ),
        (
            "algo_sort07",
            """def find_peak(a):
    def peak(i,j):
        if i==j: return i
        k=(i+j)//2
        return peak(i,k) if a[k]>a[k+1] else peak(k+1,j)
    return peak(0, len(a)-1)
""",
        ),
        (
            "algo_sort08",
            """def my_sqrt(x):
    lo, hi = 0, x+1
    while hi-lo > 1:
        m = (hi+lo)//2
        if m*m <= x: lo=m
        else: hi=m
    return lo
""",
        ),
        (
            "algo_sort10",
            """from collections import Counter
def age_sort(ages):
    counts = Counter(ages)
    return [n for n in range(131) for _ in range(counts[n])]
""",
        ),
    ],
)
def test_other_correct_strategies_are_accepted(key, code):
    result = submit(key, code)
    assert result.passed, result.message
