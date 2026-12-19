"""到期复习只在内存和临时目录里编辑，保留学员工作区原件。"""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from .manifest import Exercise, has_reference
from .runner import CheckResult, run_check
from .workspace import packaged_curriculum


def review_starter(exercise: Exercise) -> str:
    if not has_reference(exercise):
        raise ValueError("该自定义练习没有内置题面，无法创建复习副本。")
    return exercise.path(packaged_curriculum()).read_text(encoding="utf-8")


def check_review(workspace: Path, exercise: Exercise, source: str) -> CheckResult:
    """每次检查独享一个目录。即使此时已切题，运行中的检查也不会读到原答案。"""
    if not has_reference(exercise):
        return CheckResult("failed", "该练习没有内置题面。", internal_error=True)
    try:
        with TemporaryDirectory(prefix="qiaoma-review-") as folder:
            root = Path(folder)
            target = exercise.path(root)
            check = exercise.check_path(root)
            target.parent.mkdir(parents=True)
            check.parent.mkdir(parents=True)
            target.write_text(source, encoding="utf-8")
            copyfile(exercise.check_path(workspace), check)
            return run_check(root, exercise)
    except OSError as error:
        return CheckResult("failed", f"无法检查复习副本 · {error}", internal_error=True)
