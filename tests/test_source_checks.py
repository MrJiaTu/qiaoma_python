"""16 道原先靠源码子串判题的练习，验证运行行为及等价解法。"""

from shutil import copyfile

import pytest

from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import packaged_curriculum

_ROOT = packaged_curriculum()
_MANIFEST = load_manifest(_ROOT)
_KEYWORDS = {
    "context05": "suppress(",
    "concurrency01": "t.start()",
    "concurrency02": "t.join()",
    "concurrency03": "with lock",
    "concurrency05": "with sem",
    "concurrency06": "signal.wait()",
    "concurrency08": "cond.wait",
    "algo_array03": "while",
    "algo_dp01": "cache",
    "interview_coding05": "while",
    "interview_design05": "with self.lock",
}


def _submit(tmp_path, exercise_id, source):
    exercise = _MANIFEST.exercise(exercise_id)
    path, check = exercise.path(tmp_path), exercise.check_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    check.parent.mkdir(parents=True, exist_ok=True)
    copyfile(exercise.check_path(_ROOT), check)
    path.write_text(source, encoding="utf-8")
    result = run_check(tmp_path, exercise)
    assert not result.internal_error and "执行超时" not in result.message, (
        result.message
    )
    return result


@pytest.mark.parametrize("exercise_id,keyword", _KEYWORDS.items())
def test_comment_or_string_cannot_fix_the_starter(tmp_path, exercise_id, keyword):
    source = _MANIFEST.exercise(exercise_id).path(_ROOT).read_text(encoding="utf-8")
    source = source.replace("# 我还没做完\n", "")
    if exercise_id == "concurrency01":
        source = source.replace("t.join()", "download()")
    result = _submit(
        tmp_path, exercise_id, f"{source}\n# {keyword}\nnote = {keyword!r}"
    )
    assert result.status == "failed" and "检查未通过" in result.message, result.message


@pytest.mark.parametrize(
    "exercise_id,old,new",
    [
        ("context05", "suppress(FileNotFoundError)", "suppress(Exception)"),
        ("concurrency01", "target=download", "target=download()"),
        ("concurrency02", "    t.join()", "    threads[0].join()"),
        ("concurrency03", "with lock:", "with lock: pass\n        if True:"),
        ("concurrency05", "Semaphore(2)", "Semaphore(3)"),
        ("concurrency05", "        active -= 1", "    active -= 1"),
        (
            "concurrency06",
            'signal.wait()\n    departed.append("出发")',
            'departed.append("出发")\n    signal.wait()',
        ),
        ("concurrency06", "signal.wait()", "signal.set()"),
        ("concurrency08", "cond.wait_for(lambda: ready)", "if not ready: cond.wait()"),
        (
            "interview_design05",
            "with self.lock:",
            "with self.lock: pass\n        if True:",
        ),
    ],
)
def test_unused_or_misplaced_operation_fails(tmp_path, exercise_id, old, new):
    source = reference_code(_MANIFEST.exercise(exercise_id))
    assert old in source
    result = _submit(tmp_path, exercise_id, source.replace(old, new))
    assert result.status == "failed" and "检查未通过" in result.message, result.message


@pytest.mark.parametrize(
    "exercise_id,edits",
    [
        (
            "context05",
            {
                "import suppress": "import suppress as ignore",
                "with suppress(": "with ignore(",
            },
        ),
        ("concurrency01", {"t = ": "worker = ", "t.": "worker."}),
        ("concurrency02", {"t.join()": "getattr(t, 'join')()"}),
        ("concurrency03", {"lock": "guard"}),
        (
            "concurrency05",
            {
                "with sem:": "sem.acquire()\n    try:",
                "active -= 1": "active -= 1\n    finally:\n        sem.release()",
            },
        ),
        ("concurrency06", {"signal": "gate"}),
        (
            "concurrency08",
            {"cond.wait_for(lambda: ready)": "while not ready: cond.wait()"},
        ),
        (
            "interview_design05",
            {"self.lock": "self.guard", "threading.Lock": "threading.RLock"},
        ),
    ],
)
def test_aliases_and_explicit_acquire_release_pass(tmp_path, exercise_id, edits):
    answer = reference_code(_MANIFEST.exercise(exercise_id))
    for old, new in edits.items():
        assert old in answer
        answer = answer.replace(old, new)
    result = _submit(tmp_path, exercise_id, answer)
    assert result.passed, result.message


@pytest.mark.parametrize(
    "exercise_id,answer",
    [
        ("algo_array03", "def max_area(h): return 49 if len(h) == 9 else 1"),
        ("algo_dp01", "def fib(n): return {10: 55, 50: 12586269025}.get(n, n)"),
        (
            "interview_coding05",
            "def my_pow(x, n): return {10: 1024, -2: 0.25}.get(n, 1)",
        ),
    ],
)
def test_hardcoded_samples_fail(tmp_path, exercise_id, answer):
    result = _submit(tmp_path, exercise_id, f"# {_KEYWORDS[exercise_id]}\n{answer}")
    assert result.status == "failed" and "检查未通过" in result.message, result.message


@pytest.mark.parametrize(
    "exercise_id,source",
    [
        (
            "algo_array03",
            """
def max_area(h):
    i, j, best = 0, len(h) - 1, 0
    for _ in range(j):
        best = max(best, (j - i) * min(h[i], h[j]))
        if h[i] <= h[j]:
            i += 1
        else:
            j -= 1
    return best
""",
        ),
        (
            "algo_dp01",
            """
def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
""",
        ),
        (
            "interview_coding05",
            """
def my_pow(x, n):
    if n < 0:
        return 1 / my_pow(x, -n)
    if n == 0:
        return 1
    half = my_pow(x, n // 2)
    return half * half * (x if n % 2 else 1)
""",
        ),
    ],
)
def test_efficient_variants_pass(tmp_path, exercise_id, source):
    result = _submit(tmp_path, exercise_id, source)
    assert result.passed, result.message


@pytest.mark.parametrize(
    "exercise_id,note",
    [
        ("algo_array08", "sort"),
        ("algo_stack02", "min(self.data)"),
        ("algo_stack09", "max(nums[i:i + k])"),
        ("interview_basics07", "[x * 2 for"),
        ("interview_coding09", ".find( .index( needle in haystack"),
    ],
)
def test_mentions_of_forbidden_operations_are_harmless(tmp_path, exercise_id, note):
    answer = reference_code(_MANIFEST.exercise(exercise_id))
    answer = f"# 放弃旧写法 {note}\nnote = {note!r}\n{answer}"
    result = _submit(tmp_path, exercise_id, answer)
    assert result.passed, result.message


@pytest.mark.parametrize(
    "exercise_id,old,new",
    [
        ("algo_array08", "a.sort()", 'getattr(a, "so" + "rt")()'),
        ("algo_stack02", "min(self.data)", "min ( self.data )"),
        ("algo_stack09", "max(nums[i:i + k])", "max (nums[i : i+k])"),
        ("interview_basics07", "[x * 2 for", "[ 2*x for"),
        ("interview_coding09", "haystack.find(needle)", "haystack.find ( needle )"),
        ("interview_coding09", "haystack.find(needle)", "str.find(haystack, needle)"),
    ],
)
def test_formatting_or_aliases_do_not_hide_a_shortcut(tmp_path, exercise_id, old, new):
    source = _MANIFEST.exercise(exercise_id).path(_ROOT).read_text(encoding="utf-8")
    assert old in source
    answer = source.replace("# 我还没做完\n", "").replace(old, new)
    if exercise_id == "interview_basics07":
        answer = answer.replace("更快", "省内存")
    result = _submit(tmp_path, exercise_id, answer)
    assert result.status == "failed" and "检查未通过" in result.message, result.message


@pytest.mark.parametrize(
    "exercise_id,old,new",
    [
        (
            "algo_array08",
            "def merge(a, b):",
            "def merge(a, b):\n    import heapq\n    a[:] = heapq.merge(a[:len(a)-len(b)], b)\n    return a",
        ),
        ("algo_stack02", "x <= self.mins[-1]", "x < self.mins[-1]"),
        (
            "interview_basics07",
            "sum(x * 2 for x in range(n))",
            "sum(list(x * 2 for x in range(n)))",
        ),
        (
            "interview_coding09",
            "if not needle:",
            "if needle not  in  haystack: return -1\n    if not needle:",
        ),
    ],
)
def test_algorithm_constraints_are_exercised(tmp_path, exercise_id, old, new):
    source = reference_code(_MANIFEST.exercise(exercise_id))
    assert old in source
    result = _submit(tmp_path, exercise_id, source.replace(old, new))
    assert result.status == "failed" and "检查未通过" in result.message, result.message
