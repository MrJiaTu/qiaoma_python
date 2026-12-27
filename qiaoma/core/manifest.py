"""课程清单：解析工作区的 info.toml，定义课题顺序与题目元数据。

info.toml 结构::

    [[topics]]
    id = "variables"
    name = "变量与类型"
    track = "初级"
    description = "..."

    [[exercises]]
    id = "variables01"
    topic = "variables"
    title = "饭卡找零"
    difficulty = "基础"
    hints = ["思考方向", "知识点"]

题目文件与检查文件按镜像路径存放：
``exercises/<topic>/<id>.py`` 对应 ``checks/<topic>/<id>.py``。
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .workspace import packaged_curriculum, portable_name

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - 3.10 回退
    import tomli as tomllib


DIFFICULTIES = ("基础", "进阶", "挑战")


@dataclass(frozen=True)
class Topic:
    """一门课题，例如「变量与类型」。"""

    id: str
    name: str
    track: str = ""
    description: str = ""


@dataclass(frozen=True)
class Exercise:
    """一道练习题。"""

    id: str
    topic: str
    title: str = ""
    hints: list[str] = field(default_factory=list)
    difficulty: str = ""

    def path(self, workspace: Path) -> Path:
        """学员可编辑的题目文件路径。"""
        return workspace / "exercises" / self.topic / f"{self.id}.py"

    def check_path(self, workspace: Path) -> Path:
        """隐藏检查文件路径（与题目文件镜像）。"""
        return workspace / "checks" / self.topic / f"{self.id}.py"


@dataclass
class Manifest:
    """整个课程的清单。"""

    topics: list[Topic]
    exercises: list[Exercise]

    def exercise(self, exercise_id: str) -> Exercise:
        for ex in self.exercises:
            if ex.id == exercise_id:
                return ex
        raise KeyError(f"找不到题目：{exercise_id}")

    def exercises_for(self, topic_id: str) -> list[Exercise]:
        return [ex for ex in self.exercises if ex.topic == topic_id]


def load_manifest(workspace: Path) -> Manifest:
    """读取工作区 info.toml 构造清单；文件不存在时抛 FileNotFoundError。"""
    info_path = Path(workspace) / "info.toml"
    if not info_path.is_file():
        raise FileNotFoundError(f"不是敲码工作区（缺少 info.toml）：{workspace}")
    return parse_manifest(info_path.read_bytes())


def parse_manifest(content: bytes) -> Manifest:
    """工作区和只读备份预览使用相同的清单解析与校验。"""
    try:
        data = tomllib.loads(content.decode("utf-8-sig"))
        topics = [Topic(**entry) for entry in data.get("topics", [])]
        exercises = [Exercise(**entry) for entry in data.get("exercises", [])]
    except (ValueError, TypeError, RecursionError) as error:
        raise ValueError("无法解析 info.toml，请核对课程清单或从备份恢复。") from error

    # CLI 和 TUI 在拼接读写路径之前也要验证清单，避免只有 doctor 会发现坏数据。
    for items in (topics, exercises):
        if not items or not all(portable_name(item.id) for item in items):
            raise ValueError("info.toml 的课题或题目编号缺失、无效。")
        if len({item.id.casefold() for item in items}) != len(items):
            raise ValueError("info.toml 中有重复的课题或题目编号。")
    if (
        any(
            not isinstance(v, str)
            for t in topics
            for v in (t.name, t.track, t.description)
        )
        or any(
            not isinstance(e.hints, list)
            or not all(
                isinstance(v, str) for v in (e.topic, e.title, e.difficulty, *e.hints)
            )
            for e in exercises
        )
        or {e.topic for e in exercises} != {t.id for t in topics}
    ):
        raise ValueError("info.toml 中的课题、题目或提示格式不正确。")
    return Manifest(topics=topics, exercises=exercises)


@lru_cache(maxsize=1)
def _official_titles() -> dict[tuple[str, str], str]:
    """只从内置清单定位参考解答，避免误用其他课程中的同名题。"""
    course = load_manifest(packaged_curriculum())
    return {(ex.topic, ex.id): ex.title for ex in course.exercises}


def has_reference(exercise: Exercise) -> bool:
    return _official_titles().get((exercise.topic, exercise.id)) == exercise.title


def reference_code(exercise: Exercise) -> str:
    """调用方先检查解锁状态。参考代码只读，绝不写进工作区。"""
    if not has_reference(exercise):
        raise ValueError("该题没有内置参考解答。")
    path = packaged_curriculum() / "solutions" / exercise.topic / f"{exercise.id}.py"
    return path.read_text(encoding="utf-8").rstrip()
