"""到期复习只在内存和临时目录里编辑，保留学员工作区原件。"""

from datetime import date
from pathlib import Path

from .manifest import Exercise, has_reference
from .runner import CheckResult, run_check
from .workspace import packaged_curriculum


def review_status(due: date | None) -> str:
    """区分未排期的旧记录、已到期的复习与未来排期。"""
    if due is None:
        return "待首次复习"
    today = date.today()
    if due < today:
        return f"复习已逾期（原定 {due}）"
    if due == today:
        return "今天到期"
    return f"下次复习 {due}"


def review_starter(exercise: Exercise) -> str:
    if not has_reference(exercise):
        raise ValueError("该自定义练习没有内置题面，无法创建复习副本。")
    return exercise.path(packaged_curriculum()).read_text(encoding="utf-8")


def check_review(workspace: Path, exercise: Exercise, source: str) -> CheckResult:
    """每次检查独享一个目录。即使此时已切题，运行中的检查也不会读到原答案。"""
    return run_check(workspace, exercise, draft=source)
