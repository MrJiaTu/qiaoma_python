"""命令行与终端界面共用的学习统计。"""

from __future__ import annotations

from shutil import get_terminal_size
from typing import TYPE_CHECKING

from rich import get_console
from rich.cells import cell_len
from rich.text import Text

from ..core.display import symbols
from ..core.report import build_report

if TYPE_CHECKING:
    from datetime import date

    from ..core.manifest import Manifest
    from ..core.report import LearningReport
    from ..core.state import State
    from ..core.stats import LearningStats

_TEAL = "#53dfc2"
_BLUE = "#87bfff"
_GOLD = "#ffc474"
_MUTED = "#a2b8d2"


def _fit(view: Text, width: int) -> Text:
    """数字很大或自定义课题名过长时，仍按真实终端列宽折行。"""
    if all(cell_len(line) <= width for line in view.plain.splitlines()):
        return view
    return Text("\n").join(view.wrap(get_console(), max(1, width), overflow="fold"))


def _week_chart(stats: LearningStats, width: int) -> Text:
    """按检查次数绘制七列。每列至少容纳两个汉字，今天总在最右侧。"""
    week = stats.recent
    counts = [count for _, count in week]
    peak = max(counts)
    chart = Text()
    chart.append("近 7 天  ", f"bold {_BLUE}")
    chart.append(f"{week[0][0]:%m/%d} {symbols('—')} {week[-1][0]:%m/%d}", _MUTED)
    label = f"共 {sum(counts)} 次检查" if width >= 54 else f"共 {sum(counts)} 次"
    space = width - chart.cell_len - cell_len(label)
    chart.append(" " * space if space >= 1 else "\n")
    chart.append(label + "\n", "bold")

    col = max(3, width // 7)
    if peak:
        for count in counts:
            chart.append(str(count).center(col), "bold" if count else _MUTED)
        chart.append("\n")
        # 每行 8 级高度。有记录的日期至少显示一格。
        bars = symbols(" ▁▂▃▄▅▆▇█")
        heights = [max(1, round(n * 24 / peak)) if n else 0 for n in counts]
        for row in (16, 8, 0):
            for i, height in enumerate(heights):
                mark = bars[max(0, min(height - row, 8))] * (col - 2)
                if not height and not row:
                    mark = symbols("─") * (col - 2)
                color = _TEAL if i == 6 else _BLUE
                chart.append(mark.center(col), color if height else _MUTED)
            chart.append("\n")
    else:
        chart.append("\n完成一次检查即可打卡。\n", _MUTED)
        chart.append((symbols("─") * (col - 2)).center(col) * 7 + "\n", _MUTED)
    for i, (day, _) in enumerate(week):
        day_name = "一二三四五六日"[day.weekday()]
        if col < 5:
            label = ("今" if i == 6 else day_name).center(col - 1)
        else:
            label = ("今天" if i == 6 else "周" + day_name).center(col - 2)
        chart.append(label, f"bold {_TEAL}" if i == 6 else _MUTED)
    return chart


def format_stats(stats: LearningStats, *, width: int | None = None) -> Text:
    """按可用列数安排统计与活动图，窄屏上压缩间距。"""
    width = min(63, width if width is not None else get_terminal_size().columns)
    narrow = width < 54
    gap = " " if width < 39 else "  " if narrow else "      "
    view = Text()
    view.append("学习统计", "bold")
    view.append(" " * max(2, width - 20))
    if stats.today_attempts:
        view.append(symbols("✓ 今日已打卡"), f"bold {_TEAL}")
    else:
        view.append(symbols("○ 今日待打卡"), _GOLD)
    ratio = stats.completed / stats.total if stats.total else 0
    label = f"总进度 {stats.completed}/{stats.total}"
    bar_width = max(4, width - cell_len(label) - 10)
    filled = max(1, int(bar_width * ratio)) if stats.completed else 0
    view.append(f"\n\n{label}  ", "bold")
    view.append(symbols("━") * filled, _TEAL)
    view.append(symbols("─") * (bar_width - filled), _MUTED)
    view.append(f"  {ratio:>6.1%}\n", f"bold {_TEAL}")
    check = "" if narrow else "检查"
    view.append(
        f"今日{check} {stats.today_attempts} 次{gap}累计{check} {stats.attempts} 次"
        f"{gap}通过 {stats.passes} 次\n\n"
    )
    if stats.recent:
        view.append(_week_chart(stats, width))
        view.append("\n\n")
    view.append(f"连续打卡 {stats.streak} 天", f"bold {_TEAL}")
    view.append(f"{gap}最长 {stats.best_streak} 天{gap}累计 {stats.active_days} 天\n\n")

    view.append("成就  ", f"bold {_GOLD}")
    if stats.achievements:
        for i, badge in enumerate(stats.achievements):
            if i:
                view.append(
                    symbols("  ·  ") if i % (2 if narrow else 3) else "\n      ", _MUTED
                )
            view.append(badge)
    else:
        view.append("尚未解锁", _MUTED)
    if stats.next_goal:
        view.append("\n目标  ", f"bold {_BLUE}")
        view.append(stats.next_goal)
    return _fit(view, width)


def _heatmap(report: LearningReport, width: int) -> Text:
    """每格一天；颜色和字符浓度同时表示检查次数，便于纯文本阅读。"""
    days = report.recent
    active = sum(count > 0 for _, count in days)
    view = Text("近 30 天热力图  ", f"bold {_BLUE}")
    view.append(f"{days[0][0]:%m/%d} {symbols('—')} {days[-1][0]:%m/%d}", _MUTED)
    label = f"活跃 {active} 天"
    space = width - view.cell_len - cell_len(label)
    view.append(" " * space if space >= 1 else "\n")
    view.append(label + "\n", "bold")
    levels = (
        (symbols("·"), _MUTED, "0"),
        (symbols("░"), _BLUE, "1"),
        (symbols("▒"), _BLUE, symbols("2–4")),
        (symbols("▓"), _TEAL, symbols("5–9")),
        (symbols("█"), _TEAL, "10+"),
    )
    for i, (_, count) in enumerate(days):
        if width < 35 and i == 15:
            view.append("\n")
        elif i and (width >= 59 or 29 <= width < 35 or i % 5 == 0):
            view.append(" ")
        level = sum(count >= threshold for threshold in (1, 2, 5, 10))
        mark, color, _ = levels[level]
        view.append(mark, color)
    view.append("\n")
    for mark, color, label in levels:
        view.append(mark, color)
        view.append(f" {label} " if width < 40 else f" {label}  ", _MUTED)
    if width >= 34:
        view.append("次检查", _MUTED)
    return view


def _topic_table(report: LearningReport, width: int) -> Text:
    # 窄屏保留所有数字，省去进度条。
    if width < 36:
        view = Text("课题掌握度", f"bold {_BLUE}")
        for topic in report.topics:
            view.append("\n" + topic.name, "bold" if topic.completed else _MUTED)
            ratio = topic.mastered / topic.total
            view.append(
                f"\n完成 {topic.completed}/{topic.total}  掌握 {topic.mastered}  {ratio:.0%}",
                _TEAL,
            )
        return view
    bar = 12 if width >= 54 else 0
    columns = "   完成   掌握   掌握率"
    name_width = max(10, width - cell_len(columns) - bar)
    view = Text("课题掌握度", f"bold {_BLUE}")
    view.append(" " * (name_width - view.cell_len + bar) + columns, _MUTED)
    for topic in report.topics:
        name = Text(topic.name, style="bold" if topic.completed else _MUTED)
        name.truncate(name_width, overflow="ellipsis", pad=True)
        view.append("\n")
        view.append(name)
        ratio = topic.mastered / topic.total
        if bar:
            size = bar - 2
            filled = round(size * ratio)
            view.append("  " + symbols("━") * filled, _TEAL)
            view.append(symbols("─") * (size - filled), "#45617f")
        done = f"{topic.completed}/{topic.total}"
        view.append(f"{done:>7}  {topic.mastered:>5}", _MUTED)
        view.append(f"{ratio:>9.0%}", f"bold {_TEAL}" if ratio else _MUTED)
    return view


def render_report(report: LearningReport, *, width: int) -> Text:
    width = min(63, width)
    view = Text("学习报告", "bold")
    label = f"今日待复习 {report.due} 题"
    view.append(" " * max(1, width - view.cell_len - cell_len(label)))
    view.append(label + "\n\n", f"bold {_GOLD}" if report.due else _MUTED)
    view.append("独立完成率  ", f"bold {_TEAL}")
    view.append(report.independent_rate, "bold")
    if report.tracked:
        gap = "\n" if width < 42 else "  "
        view.append(f"{gap}首通未求助 {report.independent}/{report.tracked} 题", _MUTED)
    else:
        view.append("  暂无首通记录", _MUTED)
    gap = "\n" if width < 38 else "    "
    view.append(
        f"\n查看提示 {report.hints} 次{gap}查看参考解答 {report.references} 次\n\n"
    )
    view.append(_heatmap(report, width))
    view.append("\n\n薄弱课题  ", f"bold {_GOLD}")
    weak = report.weak_topics[:3]
    if weak:
        view.append("优先订正，再看错误次数", _MUTED)
        for i, topic in enumerate(weak, 1):
            label = (
                f"待订正 {topic.pending} 题   错误 {topic.failures or symbols('—')} 次"
            )
            view.append(f"\n{i}. ", _GOLD)
            name = Text(topic.name)
            name.truncate(
                max(6, width - cell_len(label) - 4), overflow="ellipsis", pad=True
            )
            view.append(name)
            view.append(("\n   " if width < 36 else " ") + label, _MUTED)
    else:
        view.append("还没有错题记录", _MUTED)
    if report.topics:
        view.append("\n\n")
        view.append(_topic_table(report, width))
    return _fit(view, width)


def format_report(
    state: State,
    manifest: Manifest,
    *,
    width: int | None = None,
    today: date | None = None,
) -> Text:
    """命令行按终端宽度渲染与 F5 相同的报告。"""
    report = build_report(state, manifest, today=today)
    return render_report(
        report, width=width if width is not None else get_terminal_size().columns
    )
