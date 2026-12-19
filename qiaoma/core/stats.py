"""按本地日期汇总判题记录和学习成就。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class LearningStats:
    completed: int
    total: int
    attempts: int
    passes: int
    today_attempts: int
    active_days: int
    streak: int
    best_streak: int
    achievements: tuple[str, ...]


def summarize(
    activity: dict[date, Counter[str]], *, completed: int, total: int, today: date
) -> LearningStats:
    days = sorted(day for day in activity if day <= today)
    streak = best = 0
    previous = None
    for day in days:
        if previous is not None and (day - previous).days > 1:
            streak = 0
        streak += 1
        best = max(streak, best)
        previous = day
    # 今天还没做题时，昨天的连续记录仍可延续。
    if previous is not None and (today - previous).days > 1:
        streak = 0

    milestones = (
        ("首题通过", completed >= 1),
        ("十题达成", completed >= 10),
        ("百题达成", completed >= 100),
        ("连续打卡 3 天", best >= 3),
        ("连续打卡 7 天", best >= 7),
        ("全课通关", completed == total > 0),
    )
    return LearningStats(
        completed=completed,
        total=total,
        attempts=sum(activity[day].total() for day in days),
        passes=sum(activity[day]["passed"] for day in days),
        today_attempts=activity[today].total() if today in activity else 0,
        active_days=len(days),
        streak=streak,
        best_streak=best,
        achievements=tuple(name for name, unlocked in milestones if unlocked),
    )
