"""随包发布的只读知识手册，命令行与答题界面共用。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from types import MappingProxyType

from rich.syntax import Syntax
from rich.text import Text

from .manifest import Topic, load_manifest, tomllib
from .workspace import packaged_curriculum


@dataclass(frozen=True)
class Lesson:
    topic: Topic
    concept: str
    explanation: str
    code: str
    output: str
    pitfall: str
    practice: str


@lru_cache(maxsize=1)
def handbook() -> Mapping[str, Lesson]:
    """教材跟随安装版本，按官方课程顺序排列，无需写入学习工作区。"""
    root = packaged_curriculum()
    data = tomllib.loads((root / "handbook.toml").read_text(encoding="utf-8"))
    return MappingProxyType(
        {
            topic.id: Lesson(topic, **data[topic.id])
            for topic in load_manifest(root).topics
        }
    )


def format_lesson(topic_id: str) -> Text:
    """示例及预期输出均来自教材，展示时只高亮，不运行代码。"""
    lesson = handbook()[topic_id]
    page = Text()
    page.append(f" {lesson.topic.track} ", "bold #111e32 on #53dfc2")
    page.append(f"  {lesson.topic.name}\n\n", "bold #ecf3ff")
    page.append(f"{lesson.concept}\n", "bold #87bfff")
    page.append(lesson.explanation)
    page.append("\n\n示例  ", "bold #53dfc2")
    page.append("Python\n", "#a2b8d2")
    code = Syntax(lesson.code, "python", theme="ansi_dark").highlight(lesson.code)
    code.rstrip()
    page.append_text(code)
    page.append("\n输出  ", "bold #53dfc2")
    page.append(lesson.output.replace("\n", "\n      "), "#ade69b")
    page.append("\n\n易错点  ", "bold #ffc474")
    page.append(lesson.pitfall)
    page.append("\n\n试一试  ", "bold #87bfff")
    page.append(lesson.practice)
    return page
