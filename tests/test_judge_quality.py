"""判题边界与实际错误提交，共享判题运行器与临时副本。"""

import pytest

from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import _matches, has_not_done_marker, run_check
from qiaoma.core.workspace import packaged_curriculum

ROOT = packaged_curriculum()
COURSE = load_manifest(ROOT)


@pytest.mark.parametrize(
    ("source", "blocked"),
    [
        ("# 我还没做完\n", True),
        ("  #我还没做完 \r\n", True),
        ("# 我还没做完\nx = (", True),
        ('text = """\n# 我还没做完\n"""', False),
        ("# 说明：删掉「我还没做完」再检查\n", False),
        ('value = "我还没做完"', False),
    ],
)
def test_marker_is_an_actual_comment_line(source, blocked):
    assert has_not_done_marker(source) is blocked


@pytest.mark.parametrize(
    "check",
    [
        "",
        "  # 这里没有检查",
        "pass",
        '"""说明"""',
        "import math",
        "expected = 65",
        "change == 65",
        "print('ok')",
        "assert (change == 65, '检查结果')",
        "def verify():\n    assert change == 65",
    ],
)
def test_empty_checker_cannot_pass_or_run_student_code(workspace, check):
    ex = load_manifest(workspace).exercise("variables01")
    ex.path(workspace).write_text("open('ran', 'w')", encoding="utf-8")
    ex.check_path(workspace).write_text(check, encoding="utf-8")
    result = run_check(workspace, ex)
    assert result.internal_error and not result.passed and not result.counts_as_attempt
    assert "检查文件" in result.message and not (workspace / "ran").exists()


def test_nested_answers_distinguish_bool_and_allow_numeric_roundoff():
    assert not _matches({"x": [True]}, {"x": [1]}, 1e-9)
    assert not _matches((2**60 + 1,), (2**60,), 1e-9)
    assert _matches([{"x": 0.1 + 0.2}], [{"x": 0.3}], 1e-9)
    assert not _matches([1, 2], (1, 2), 1e-9)


@pytest.mark.parametrize(
    "wrong,correct",
    [
        ({True: "a"}, {1: "a"}),
        ({(False, 7)}, {(0, 7)}),
        ({1, 2}, {True, 2}),
        (float(2**60), 2**60 + 1),
    ],
)
def test_exact_integer_values_and_container_keys(wrong, correct):
    assert not _matches(wrong, correct, 1e-9)
    assert _matches(correct, correct, 1e-9)


@pytest.mark.parametrize(
    "key",
    [
        "generators06",
        "concurrency04",
        "concurrency07",
        "algo_tree01",
        "algo_sort07",
        "interview_coding03",
    ],
)
def test_starters_fail_quickly_with_useful_feedback(key):
    ex = COURSE.exercise(key)
    starter = ex.path(ROOT).read_text(encoding="utf-8").replace("# 我还没做完\n", "")
    result = run_check(ROOT, ex, draft=starter, timeout=5)
    assert not result.passed and result.counts_as_attempt
    assert "检查未通过" in result.message, result.message
    assert run_check(ROOT, ex, draft=reference_code(ex)).passed


@pytest.mark.parametrize(
    ("key", "old", "new"),
    [
        ("closures01", "price * rate", "price * 0.8"),
        ("decorators03", "func(*args, **kwargs)", "func(*args)"),
        ("decorators05", "time.time() - start", "0.05"),
        ("decorators06", "range(times)", "range(3)"),
        (
            "context03",
            "try:\n        yield\n    finally:\n        events",
            "yield\n    events",
        ),
        ("context08", "with closing(spider):\n    pass", "spider.close()"),
        (
            "async04",
            "task = asyncio.create_task(cook())\n    await take_order()\n    await task",
            "await take_order()\n    await cook()",
        ),
        (
            "async05",
            "return await asyncio.wait_for(slow_deliver(), timeout=0.01)",
            'return "超时改派"',
        ),
        ("algo_sort01", "arr = list(nums)", "arr = nums"),
        ("algo_sort03", "left[i] <= right[j]", "left[i] < right[j]"),
        ("algo_sort05", "ans = -1", "ans = len(nums)"),
        ("algo_stack06", "counts.most_common(k)", "list(counts.items())[:k]"),
        (
            "algo_dp08",
            "result.append(list(path))",
            "result.extend([list(path), list(path)])",
        ),
        ("interview_basics02", "items is None", "not items"),
        (
            "interview_basics03",
            "identity_equal = a is b",
            "identity_equal = a is not c",
        ),
        (
            "interview_design04",
            "packets.append(remaining)",
            "packets.append(float(remaining))",
        ),
        ("interview_design09", "(-self.scores[p], p)", "-self.scores[p]"),
    ],
)
def test_common_mistakes_fail_even_if_initial_example_matches(key, old, new):
    ex = COURSE.exercise(key)
    correct = reference_code(ex)
    assert old in correct
    result = run_check(ROOT, ex, draft=correct.replace(old, new))
    assert not result.passed and result.counts_as_attempt, result.message
    assert not result.message.startswith(("执行超时", "程序提前退出")), result.message


@pytest.mark.parametrize(
    ("key", "old", "new"),
    [
        ("decorators05", "time.time()", "time.perf_counter()"),
        (
            "async04",
            "task = asyncio.create_task(cook())\n    await take_order()\n    await task",
            "await asyncio.gather(cook(), take_order())",
        ),
        ("algo_dp08", "result.append(list(path))", "result.insert(0, path[::-1])"),
        (
            "algo_stack06",
            "return [x for x, _ in counts.most_common(k)]",
            "return sorted(counts, key=lambda x: (-counts[x], -x))[:k]",
        ),
        ("interview_basics03", "a is b", "id(a) == id(b)"),
        ("interview_design04", "import random", "from random import randint as pick"),
    ],
)
def test_equivalent_solutions_are_accepted(key, old, new):
    ex = COURSE.exercise(key)
    correct = reference_code(ex)
    assert old in correct
    draft = correct.replace(old, new).replace("random.randint(", "pick(")
    result = run_check(ROOT, ex, draft=draft)
    assert result.passed, result.message


def test_forward_annotations_have_a_real_module(workspace):
    ex = load_manifest(workspace).exercise("variables01")
    ex.path(workspace).write_text(
        "from __future__ import annotations\nfrom dataclasses import dataclass\n"
        "@dataclass\nclass Book:\n    title: str\n",
        encoding="utf-8",
    )
    ex.check_path(workspace).write_text(
        "assert Book('书').title == '书'", encoding="utf-8"
    )
    assert run_check(workspace, ex).passed


@pytest.mark.parametrize(
    ("key", "function", "step"),
    [
        ("ledger01", "monthly_totals", 1),
        ("grades01", "rank_class", 2),
        ("organizer01", "plan_files", 3),
    ],
)
def test_project_feedback_identifies_the_wrong_step(key, function, step):
    ex = COURSE.exercise(key)
    draft = reference_code(ex) + f"\n\ndef {function}(*args):\n    return None\n"
    result = run_check(ROOT, ex, draft=draft)
    assert not result.passed and result.counts_as_attempt, result.message
    assert [case.passed for case in result.cases] == [
        number != step for number in (1, 2, 3)
    ]
    assert result.message.startswith(f"{step} · "), result.message


@pytest.mark.parametrize(
    ("key", "change", "diagnostic"),
    [
        (
            "generators04",
            "def fib():\n    yield from (1,1,2,3,5,8,13,21,34,55)",
            "递推",
        ),
        ("generators07", "def all_dishes(a,b):\n    yield from [*a,*b]", "提前"),
        (
            "generators08",
            "def read_lines(path):\n    with open(path, encoding='utf-8') as f:\n        yield from f.readlines()",
            "整份日志",
        ),
        ("algo_stack04", "MyQueue.pop = lambda self: self.a.pop(0)", "栈"),
        (
            "algo_dp02",
            "def climb(n):\n    if n <= 2: return n\n    return climb(n-1) + climb(n-2)",
            "反复求解",
        ),
        (
            "algo_dp07",
            (
                "def permute(nums):\n    from itertools import permutations\n"
                "    return [list(p) for p in permutations(range(1, len(nums)+1))]"
            ),
            "传入的元素",
        ),
        (
            "algo_tree09",
            "_old_lca = lca\ndef lca(tree, p, q):\n    return None if min(p, q) < 0 else _old_lca(tree, p, q)",
            "负数",
        ),
    ],
)
def test_example_only_algorithms_fail_with_feedback(key, change, diagnostic):
    ex = COURSE.exercise(key)
    result = run_check(ROOT, ex, draft=reference_code(ex) + "\n\n" + change, timeout=5)
    assert not result.passed and result.counts_as_attempt, result.message
    assert diagnostic in result.message and "检查未通过" in result.message
    assert any(case.passed for case in result.cases)
    assert any(not case.passed for case in result.cases)


@pytest.mark.parametrize(
    ("key", "change"),
    [
        (
            "generators08",
            (
                "def read_lines(path):\n    from pathlib import Path\n"
                "    with Path(path).open(encoding='utf-8') as stream:\n        yield from stream"
            ),
        ),
        (
            "algo_dp02",
            (
                "from functools import lru_cache\n@lru_cache(None)\n"
                "def climb(n):\n    return n if n<3 else climb(n-1) + climb(n-2)"
            ),
        ),
        (
            "algo_dp07",
            "_permute = permute\ndef permute(nums):\n    return list(reversed(_permute(nums)))",
        ),
    ],
)
def test_algorithm_checks_allow_other_valid_implementations(key, change):
    ex = COURSE.exercise(key)
    result = run_check(ROOT, ex, draft=reference_code(ex) + "\n\n" + change)
    assert result.passed, result.message
