"""按本地日期汇总判题记录和学习成就。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta

_COURSE_GOALS = (("首题通过", 1), ("十题达成", 10), ("百题达成", 100))
_STREAK_GOALS = (3, 7)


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
    recent: tuple[tuple[date, int], ...] = ()
    next_goal: str | None = None


def _next_goal(completed: int, total: int, streak: int, best: int) -> str | None:
    """优先推荐能在本课程达成的下一项成就，通关后可继续复习打卡。"""
    for title, target in (*_COURSE_GOALS, ("全课通关", total)):
        if completed < target <= total:
            return f"再通过 {target - completed} 题，解锁「{title}」"
    if total:
        for target in _STREAK_GOALS:
            if best < target:
                return f"再连续打卡 {target - streak} 天，解锁「连续打卡 {target} 天」"
    return None


def summarize(
    activity: dict[date, Counter[str]],
    *,
    completed: int,
    total: int,
    today: date,
    core_complete: bool = False,
) -> LearningStats:
    daily = {}
    for day, counts in activity.items():
        attempts = counts["passed"] + counts["failed"]
        if day <= today and attempts > 0:
            daily[day] = attempts
    days = sorted(daily)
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

    week = (today - timedelta(days=offset) for offset in range(6, -1, -1))
    badges = [name for name, target in _COURSE_GOALS if completed >= target]
    badges.extend(f"连续打卡 {target} 天" for target in _STREAK_GOALS if best >= target)
    if core_complete:
        badges.append("主课通关")
    if completed == total > 0:
        badges.append("全课通关")
    return LearningStats(
        completed=completed,
        total=total,
        attempts=sum(daily.values()),
        passes=sum(activity[day]["passed"] for day in days),
        today_attempts=daily.get(today, 0),
        active_days=len(days),
        streak=streak,
        best_streak=best,
        achievements=tuple(badges),
        recent=tuple((day, daily.get(day, 0)) for day in week),
        next_goal=_next_goal(completed, total, streak, best),
    )
