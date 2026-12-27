"""宽屏编辑区的学习摘要。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from rich.text import Text
from textual.widgets import Static

from ..core.display import symbols

if TYPE_CHECKING:
    from ..core.manifest import Manifest
    from ..core.state import State
    from ..core.stats import LearningStats


class StudySummary(Static):
    DEFAULT_CSS = """
    StudySummary {
        display: none;
        width: 28;
        height: 1fr;
        border: round #37506c;
        border-title-color: #87bfff;
        color: #ecf3ff;
        background: #111e32;
        padding: 1 2;
        overflow-y: auto;
        scrollbar-size-vertical: 1;
    }
    """

    def __init__(self) -> None:
        super().__init__()
        self.border_title = "学习概览"

    def show_progress(
        self, manifest: Manifest, state: State, stats: LearningStats, topic: str
    ) -> None:
        done, total = state.topic_progress(manifest, topic)
        block = Text()
        muted = "#a2b8d2"
        teal = "bold #53dfc2"
        separator = symbols("\n─────────────────────\n")
        block.append("本课题", muted)
        block.append(f"     {done:>2} / {total} 题\n", teal)
        filled = 10 * done // total if total else 0
        block.append(" ".join([symbols("━")] * filled), teal)
        if 0 < filled < 10:
            block.append(" ")
        block.append(" ".join([symbols("━")] * (10 - filled)), "#37506c")
        block.append(separator, "#37506c")
        block.append("今日检查", muted)
        block.append(f"     {stats.today_attempts:>5} 次\n", "bold")
        block.append("连续打卡", muted)
        block.append(f"     {stats.streak:>5} 天\n", teal)
        block.append("累计通过", muted)
        block.append(f" {stats.completed:>3} / {stats.total:>3} 题", "bold")
        block.append(separator, "#37506c")
        block.append("F7  复习", "bold #87bfff")
        due = state.due_exercises(manifest)
        if due:
            block.append(f"\nD 到期复习   {len(due):>4} 题", "#ffc474")
        elif upcoming := state.upcoming_review(manifest):
            block.append(f"\n下次 {upcoming[0]:%m/%d}   {upcoming[1]:>4} 题", "#87bfff")
        for label, source in (("错题本", "mistakes"), ("收藏夹", "favorites")):
            count = len(state.review_exercises(manifest, source))
            block.append(f"\n{label}", muted)
            block.append(f"       {count:>5} 题", "bold")
        if stats.next_goal:
            block.append(separator, "#37506c")
            block.append(symbols("★  下一成就\n"), "bold #ffc474")
            block.append(stats.next_goal.replace("，", "\n", 1))
        self.update(block)
