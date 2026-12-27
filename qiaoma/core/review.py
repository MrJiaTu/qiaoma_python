"""到期复习只在内存和临时目录里编辑，保留学员工作区原件。"""

from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from .manifest import Exercise, has_reference
from .workspace import packaged_curriculum

if TYPE_CHECKING:
    from .runner import CheckResult

REVIEW_SOURCES = {
    "mistakes": "错题本",
    "favorites": "收藏夹",
    "targeted": "专项练习",
    "due": "到期复习",
}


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
        # 没有原题时从空白开始。只放入一行注释，避免带出旧答案。
        title = " ".join(exercise.title.split()) or exercise.id
        return (
            f"# 自定义练习 · {title}\n# 从空白副本重做，原答案不变。\n\n# 我还没做完\n"
        )
    return exercise.path(packaged_curriculum()).read_text(encoding="utf-8")


def check_review(workspace: Path, exercise: Exercise, source: str) -> "CheckResult":
    """每次检查独享一个目录。即使此时已切题，运行中的检查也不会读到原答案。"""
    from .runner import run_check

    return run_check(workspace, exercise, draft=source)
