"""利用本地记录按课程汇总学习报告。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .manifest import Manifest
    from .state import State


@dataclass(frozen=True)
class TopicReport:
    name: str
    total: int
    completed: int
    mastered: int
    pending: int
    failures: int


@dataclass(frozen=True)
class LearningReport:
    topics: tuple[TopicReport, ...]
    due: int
    tracked: int
    independent: int
    hints: int
    references: int
    recent: tuple[tuple[date, int], ...]

    @property
    def independent_rate(self) -> str:
        return f"{self.independent / self.tracked:.0%}" if self.tracked else "—"

    @property
    def weak_topics(self) -> list[TopicReport]:
        """优先处理待订正题目，按历史错误次数打破平局，同分保留课程顺序。"""
        return sorted(
            (t for t in self.topics if t.pending or t.failures),
            key=lambda t: (-t.pending, -t.failures),
        )


def build_report(
    state: State, manifest: Manifest, *, today: date | None = None
) -> LearningReport:
    today = today or date.today()
    names = {t.id: t.name for t in manifest.topics}
    groups: dict[str, list[str]] = {key: [] for key in names}
    independent = tracked = hints = references = 0
    for ex in manifest.exercises:
        groups.setdefault(ex.topic, []).append(ex.id)
        # 老进度只有完成标记，不能据此推断首次通过时是否用过提示。
        first = state.independent(ex.id)
        if first is not None:
            tracked += 1
            independent += first
        level1, level2, reference = state.help_counts(ex.id)
        hints += level1 + level2
        references += reference

    topics = tuple(
        TopicReport(
            name=names.get(key, key),
            total=len(ids),
            completed=sum(state.is_done(i) for i in ids),
            mastered=sum(state.mastery(i) == "已掌握" for i in ids),
            pending=sum(i in state.mistakes for i in ids),
            failures=sum(state.failure_counts[i] for i in ids),
        )
        for key, ids in groups.items()
        if ids
    )
    month = (today - timedelta(days=i) for i in range(29, -1, -1))
    return LearningReport(
        topics=topics,
        due=len(state.due_exercises(manifest, today=today)),
        tracked=tracked,
        independent=independent,
        hints=hints,
        references=references,
        recent=tuple((day, state.attempts_on(day)) for day in month),
    )
