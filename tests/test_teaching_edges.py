"""树的零值、跨机器 ID 与布隆过滤器碰撞的教学边界。"""

from runpy import run_path
from shutil import copyfile

import pytest

from qiaoma.core.manifest import load_manifest
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import packaged_curriculum

ROOT = packaged_curriculum()
SOLUTIONS = packaged_curriculum() / "solutions"
IDS = ("algo_tree09", "interview_design06", "interview_design07")


def _submit(tmp_path, exercise_id, answer=None):
    exercise = load_manifest(ROOT).exercise(exercise_id)
    if answer is None:
        answer = (
            exercise.path(ROOT)
            .read_text(encoding="utf-8")
            .replace("# 我还没做完\n", "")
        )
    path = exercise.path(tmp_path)
    check = exercise.check_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    check.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(answer, encoding="utf-8")
    copyfile(exercise.check_path(ROOT), check)
    result = run_check(tmp_path, exercise)
    assert not result.internal_error, result.message
    return result


@pytest.mark.parametrize("exercise_id", IDS)
def test_unmodified_starter_fails(tmp_path, exercise_id):
    assert _submit(tmp_path, exercise_id).status == "failed"


@pytest.mark.parametrize("exercise_id", IDS)
def test_references_pass(tmp_path, exercise_id):
    exercise = load_manifest(ROOT).exercise(exercise_id)
    answer = SOLUTIONS / exercise.topic / f"{exercise_id}.py"
    result = _submit(tmp_path, exercise_id, answer.read_text(encoding="utf-8"))
    assert result.passed, result.message


def test_zero_is_not_missing(tmp_path):
    source = """
class TreeNode:
    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right = val, left, right

def lca(root, p, q):
    if root is None or root.val in (p, q):
        return root.val if root else None
    left, right = lca(root.left, p, q), lca(root.right, p, q)
    return root.val if left and right else left or right

root = TreeNode(3, TreeNode(5, TreeNode(6), TreeNode(2)), TreeNode(1, TreeNode(0), TreeNode(8)))
"""
    result = _submit(tmp_path, "algo_tree09", source)
    assert result.status == "failed" and "0" in result.message


def test_id_spaces_must_not_overlap(tmp_path):
    source = """
class Snowflake:
    def __init__(self, machine_id):
        self.machine_id = machine_id
        self.counts = {}

    def next_id(self, ts):
        seq = self.counts.get(ts, 0)
        self.counts[ts] = seq + 1
        return ts * 10000 + self.machine_id * 100 + seq
"""
    result = _submit(tmp_path, "interview_design06", source)
    assert result.status == "failed" and "机器" in result.message
    # 合法的十进制方案也应通过，不指定二进制位宽。
    alternate = source.replace(
        "10000 + self.machine_id * 100", "1000000 + self.machine_id * 1000"
    )
    assert _submit(tmp_path, "interview_design06", alternate).passed


def test_id_reference_rejects_overflow_and_clock_rollback():
    snowflake = run_path(str(SOLUTIONS / "interview_design/interview_design06.py"))[
        "Snowflake"
    ]
    for bad_id in (-1, 1024):
        with pytest.raises(ValueError):
            snowflake(bad_id)
    generator = snowflake(1023)
    ids = {generator.next_id(0) for _ in range(4096)}
    assert len(ids) == 4096
    with pytest.raises(OverflowError):
        generator.next_id(0)
    assert generator.next_id(1) not in ids
    with pytest.raises(ValueError):
        generator.next_id(0)


def test_bloom_partial_overlap_and_legal_false_positive(tmp_path):
    source = """
class BloomFilter:
    def __init__(self, size=64):
        self.bits = [False] * size

    def _hashes(self, item):
        return [0, 1]  # 模拟所有输入都发生哈希碰撞

    def add(self, item):
        for index in self._hashes(item):
            self.bits[index] = True

    def might_contain(self, item):
        return all(self.bits[i] for i in self._hashes(item))
"""
    result = _submit(tmp_path, "interview_design07", source)
    assert result.passed, result.message
    result = _submit(tmp_path, "interview_design07", source.replace("all(", "any("))
    assert result.status == "failed" and "部分" in result.message
