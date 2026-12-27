"""参考解答套件：确保每道题都存在可通过的解答。

将学习者可查看的参考代码写入临时工作区，逐题运行隐藏检查。
"""

from __future__ import annotations

from pathlib import Path

from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import init_workspace, packaged_curriculum

SOLUTION_ROOT = packaged_curriculum() / "solutions"


def test_reference_solutions_pass_all_checks(tmp_path: Path):
    workspace = init_workspace(tmp_path / "ws")
    manifest = load_manifest(workspace)
    for exercise in manifest.exercises:
        exercise.path(workspace).write_text(
            reference_code(exercise) + "\n", encoding="utf-8"
        )
        result = run_check(workspace, exercise, timeout=15)
        assert result.passed, f"{exercise.id} 参考解答未通过：{result.message}"
        names = [case.name.strip() for case in result.cases]
        assert names and all(names) and len(names) == len(set(names)), (
            exercise.id,
            names,
        )
        assert all(case.passed for case in result.cases), exercise.id


def test_every_exercise_has_solution(tmp_path: Path):
    """每道题均应有可用的参考解答。"""
    workspace = init_workspace(tmp_path / "ws")
    manifest = load_manifest(workspace)
    missing = [
        exercise.id
        for exercise in manifest.exercises
        if not (SOLUTION_ROOT / exercise.topic / f"{exercise.id}.py").is_file()
    ]
    assert not missing, f"缺少参考解答（{len(missing)} 题）：{missing[:10]}..."
