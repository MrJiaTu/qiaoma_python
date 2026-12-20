"""到期复习只在内存和临时目录里编辑，保留学员工作区原件。"""

from pathlib import Path

from .manifest import Exercise, has_reference
from .runner import CheckResult, run_check
from .workspace import packaged_curriculum


def review_starter(exercise: Exercise) -> str:
    if not has_reference(exercise):
        raise ValueError("该自定义练习没有内置题面，无法创建复习副本。")
    return exercise.path(packaged_curriculum()).read_text(encoding="utf-8")


def check_review(workspace: Path, exercise: Exercise, source: str) -> CheckResult:
    """每次检查独享一个目录。即使此时已切题，运行中的检查也不会读到原答案。"""
    return run_check(workspace, exercise, draft=source)
