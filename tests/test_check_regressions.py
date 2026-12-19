"""回归用例：删掉标记不能代替修题，等价写法也应通过。"""

from pathlib import Path
from shutil import copyfile

import pytest

from qiaoma.core.manifest import load_manifest
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import packaged_curriculum

EXERCISES = ("strings10", "closures08", "dataclass08", "concurrency09", "algo_dp05")
SOLUTIONS = Path(__file__).parent / "solutions"


@pytest.fixture
def check(tmp_path):
    root = packaged_curriculum()
    manifest = load_manifest(root)

    def submit(exercise_id, answer=None):
        exercise = manifest.exercise(exercise_id)
        path = exercise.path(tmp_path)
        check_path = exercise.check_path(tmp_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        check_path.parent.mkdir(parents=True, exist_ok=True)
        copyfile(exercise.check_path(root), check_path)
        if answer is None:
            template = exercise.path(root).read_text(encoding="utf-8")
            answer = template.replace("# 我还没做完\n", "")
        path.write_text(answer, encoding="utf-8")
        result = run_check(tmp_path, exercise)
        assert not result.internal_error, result.message
        return result

    return submit


@pytest.mark.parametrize("exercise_id", EXERCISES)
def test_marker_removal_alone_fails(check, exercise_id):
    result = check(exercise_id)
    assert result.status == "failed"
    assert "检查未通过" in result.message


@pytest.mark.parametrize("exercise_id", EXERCISES)
def test_reference_answer_still_passes(check, exercise_id):
    exercise = load_manifest(packaged_curriculum()).exercise(exercise_id)
    answer = SOLUTIONS / exercise.topic / f"{exercise_id}.py"
    result = check(exercise_id, answer.read_text(encoding="utf-8"))
    assert result.passed, result.message


@pytest.mark.parametrize(
    "exercise_id,answer",
    [
        (
            "strings10",
            'code: str\ncode = "12321"\nis_lucky = code == "".join(reversed(code))',
        ),
        (
            "closures08",
            (
                "from operator import itemgetter\n"
                "goods = [('月饼', 300), ('大闸蟹', 500), ('茶叶', 200)]\n"
                "ranking = sorted(goods, key=itemgetter(1), reverse=True)"
            ),
        ),
        (
            "dataclass08",
            'menu: dict[str,float] = {"鱼香肉丝": 28.0, "麻婆豆腐": 18.0}',
        ),
        (
            "dataclass08",
            (
                "from __future__ import annotations\nfrom typing import Dict as D\n"
                'menu: D[str, float] = {"鱼香肉丝": 28.0, "麻婆豆腐": 18.0}'
            ),
        ),
        (
            "concurrency09",
            (
                "from concurrent.futures import ThreadPoolExecutor as Pool\n"
                "def download(n): return f'图{n}'\n"
                "with Pool(2) as workers:\n"
                "    pending = workers.map(download, range(1, 6))\n"
                "results = list(pending)"
            ),
        ),
        (
            "algo_dp05",
            (
                "def knapsack(items, capacity):\n"
                "    dp = [0] * (capacity + 1)\n"
                "    for weight, value in items:\n"
                "        for i in reversed(range(weight, capacity + 1)):\n"
                "            dp[i] = max(dp[i], dp[i - weight] + value)\n"
                "    return dp[-1]"
            ),
        ),
    ],
)
def test_alternative_answer_passes(check, exercise_id, answer):
    result = check(exercise_id, answer)
    assert result.passed, result.message


@pytest.mark.parametrize(
    "exercise_id,answer",
    [
        ("strings10", 'code = "12321"\nis_lucky = code[0] == code[-1]'),
        ("strings10", 'code = "12321"\nis_lucky = code == "12321"'),
        (
            "closures08",
            (
                "goods = [('月饼', 300), ('大闸蟹', 500), ('茶叶', 200)]\n"
                "ranking = [('大闸蟹', 500), ('月饼', 300), ('茶叶', 200)]"
            ),
        ),
        (
            "dataclass08",
            (
                "other: dict[str, float] = {}\n"
                'menu: dict[str, int] = {"鱼香肉丝": 28.0, "麻婆豆腐": 18.0}'
            ),
        ),
        (
            "concurrency09",
            (
                "from concurrent.futures import ThreadPoolExecutor\n"
                "def download(n): return f'图{n}'\n"
                "with ThreadPoolExecutor(2) as pool:\n"
                "    pool.map(download, [])\n"
                "    results = [download(n) for n in range(1, 6)]"
            ),
        ),
        (
            "algo_dp05",
            (
                "def knapsack(items, capacity):\n"
                "    dp = [0] * (capacity + 1)\n"
                "    for w, v in set(items):\n"
                "        for i in range(capacity, w - 1, -1):\n"
                "            dp[i] = max(dp[i], dp[i - w] + v)\n"
                "    return dp[-1]"
            ),
        ),
    ],
)
def test_wrong_generalization_fails(check, exercise_id, answer):
    result = check(exercise_id, answer)
    assert result.status == "failed"
    assert "检查未通过" in result.message
