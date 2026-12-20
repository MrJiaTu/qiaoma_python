"""正确性和代表性输入上的运行步数，避免用源码字串判断复杂度。"""

import pytest

from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.review import check_review
from qiaoma.core.workspace import packaged_curriculum

ROOT = packaged_curriculum()
MANIFEST = load_manifest(ROOT)
SLOW = {
    "algo_array10": """def max_profit(prices):
    best = i = 0
    while i < len(prices):
        j = i + 1
        while j < len(prices):
            best = max(best, prices[j] - prices[i])
            j += 1
        i += 1
    return best""",
    "algo_stack07": """def next_greater(nums):
    out = []
    for i, x in enumerate(nums):
        j = i + 1
        while j < len(nums) and nums[j] <= x:
            j += 1
        out.append(nums[j] if j < len(nums) else -1)
    return out""",
    "algo_stack08": """def subarray_sum(nums, k):
    count = 0
    for i in range(len(nums)):
        j = i
        total = 0
        while j < len(nums):
            total += nums[j]
            count += total == k
            j += 1
    return count""",
    "algo_stack10": """def has_pair_with_diff(nums, k):
    for i, x in enumerate(nums):
        j = i + 1
        while j < len(nums):
            if abs(nums[j] - x) == k:
                return True
            j += 1
    return False""",
}


@pytest.mark.parametrize("key", SLOW)
def test_comments_do_not_change_grade(key):
    ex = MANIFEST.exercise(key)
    source = "# for for for\nbefore = 'for'\n" + reference_code(ex)
    result = check_review(ROOT, ex, source)
    assert result.passed, result.message


@pytest.mark.parametrize("key", SLOW)
def test_slow_enumeration_with_while_is_reported(key):
    result = check_review(ROOT, MANIFEST.exercise(key), SLOW[key])
    assert not result.passed and not result.internal_error
    assert "避免" in result.message
