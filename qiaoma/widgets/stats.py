"""命令行与终端界面共用的学习统计。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from rich.text import Text

if TYPE_CHECKING:
    from ..core.stats import LearningStats


def format_stats(stats: LearningStats) -> Text:
    ratio = stats.completed / stats.total if stats.total else 0
    filled = int(24 * ratio)
    view = Text()
    view.append("学习统计    ", "bold")
    if stats.today_attempts:
        view.append("✓ 今日已打卡", "green")
    else:
        view.append("今日待打卡", "yellow")
    view.append(f"\n\n总进度 {stats.completed}/{stats.total}  ", "bold")
    view.append("━" * filled, "cyan")
    view.append("─" * (24 - filled), "dim")
    view.append(f"  {ratio:.1%}\n\n")
    view.append(
        f"今日检查 {stats.today_attempts} 次    累计检查 {stats.attempts} 次"
        f"    通过 {stats.passes} 次\n"
        f"连续打卡 {stats.streak} 天    最长 {stats.best_streak} 天"
        f"    累计 {stats.active_days} 天\n\n"
    )
    view.append("成就  ", "bold")
    if stats.achievements:
        for i, badge in enumerate(stats.achievements):
            if i:
                view.append("  ·  " if i % 3 else "\n      ", "dim")
            view.append(badge, "yellow")
    else:
        view.append("通过第一题，解锁你的首个成就。", "dim")
    return view
