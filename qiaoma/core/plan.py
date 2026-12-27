"""按本地日期、学习记录和当前解锁状态动态安排练习。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from rich.cells import cell_len
from rich.text import Text

from .display import symbols
from .manifest import Exercise, Manifest
from .state import MAX_GOAL, State

# 按此顺序练习。每通过一题重新选题，上一题可能刚刚解锁了下一题。
GOALS = {"review": "到期复习", "new": "学习新题", "challenge": "挑战练习"}
_COLORS = {"review": "#87bfff", "new": "#53dfc2", "challenge": "#ffc474"}
_MUTED = "#a2b8d2"


def set_goals(
    state: State,
    *,
    new: int | None = None,
    review: int | None = None,
    challenge: int | None = None,
) -> None:
    """只修改指定的每日目标，0 表示关闭该项。全部验证通过后再保存。"""
    changes = {}
    for key, value in (("new", new), ("review", review), ("challenge", challenge)):
        if value is None:
            continue
        if type(value) is not int or not 0 <= value <= MAX_GOAL:
            raise ValueError(f"{GOALS[key]}目标应为 0 到 {MAX_GOAL} 之间的整数")
        changes[key] = value
    if changes:
        with state.edit() as latest:
            latest.daily_goals.update(changes)


def adjust_goal(state: State, key: str, step: int | None) -> None:
    """按键表示相对改动，须拿到锁后再读取基数。None 表示关闭这一项。"""
    if key not in GOALS or (
        step is not None and (type(step) is not int or abs(step) != 1)
    ):
        raise ValueError("请选择一个目标，逐题调整或关闭。")
    with state.edit() as latest:
        value = 0 if step is None else latest.daily_goals[key] + step
        if 0 <= value <= MAX_GOAL:
            latest.daily_goals[key] = value


@dataclass(frozen=True)
class _Goal:
    key: str
    target: int
    done: int
    exercise: Exercise | None
    unavailable: str

    @property
    def remaining(self) -> int:
        return max(self.target - self.done, 0)

    @property
    def status(self) -> str:
        if not self.target:
            return "已关闭"
        if not self.remaining:
            return "已达标"
        if self.exercise is None:
            return self.unavailable
        return f"还差 {self.remaining} 题"


def _plan(state: State, manifest: Manifest, today: date) -> list[_Goal]:
    counts = state.daily_counts(today=today)
    due = state.due_exercises(manifest, today=today)
    candidates = {"review": due[0]} if due else {}
    unavailable = {"review": "暂无到期", "new": "暂无新题", "challenge": "暂无挑战"}
    topic = next(
        (e.topic for e in manifest.exercises if e.id == state.current_id), None
    )
    tracks = {t.id: t.track for t in manifest.topics}
    track = tracks.get(topic, next(iter(tracks.values()), ""))
    started = {ex.topic for ex in manifest.exercises if ex.id in state.completed}
    pending: set[str] = set()
    for ex in manifest.exercises:
        if ex.id in state.completed:
            continue
        key = "challenge" if ex.difficulty == "挑战" else "new"
        # 每个课题只有第一个未完成项可选。一次扫描即可判断，不重复构建前驱列表。
        locked = ex.topic in pending
        pending.add(ex.topic)
        # 面试与实战有首题即挑战的课题，不能直接推荐给刚入门的学员。
        if (
            key == "challenge"
            and ex.topic not in started
            and tracks.get(ex.topic, "") != track
        ):
            if unavailable[key] == "暂无挑战":
                unavailable[key] = "可切换轨道"
            continue
        if locked:
            unavailable[key] = "先做前置题" if key == "challenge" else "尚待解锁"
            continue
        previous = candidates.get(key)
        if (
            previous is None
            or ex.topic == topic
            or (tracks.get(previous.topic) != track and tracks.get(ex.topic) == track)
        ):
            candidates[key] = ex
    return [
        _Goal(
            key,
            state.daily_goals[key],
            counts[key],
            candidates.get(key),
            unavailable[key],
        )
        for key in GOALS
    ]


def _next(goals: list[_Goal]) -> tuple[str, Exercise] | None:
    for goal in goals:
        if goal.remaining and goal.exercise is not None:
            return goal.key, goal.exercise
    return None


def next_item(
    state: State, manifest: Manifest, *, today: date | None = None
) -> tuple[str, Exercise] | None:
    """返回今日可做的下一题及其类型，不改写进度。"""
    return _next(_plan(state, manifest, today or date.today()))


def _row(goal: _Goal, width: int, selected: bool) -> Text:
    color = _COLORS[goal.key] if goal.target or selected else _MUTED
    if width < 32:
        row = Text(
            symbols("▸ ") if selected else "  ", style="on #213854" if selected else ""
        )
        row.append(GOALS[goal.key], f"bold {color}")
        count = f"{goal.done}/{goal.target}" if goal.target else symbols("—")
        row.append(" " + count, "bold")
        status = goal.status
        if goal.remaining and goal.exercise:
            status = f"差{goal.remaining}题"
        elif cell_len(status) > 6:
            status = {
                "先做前置题": "待解锁",
                "尚待解锁": "待解锁",
                "可切换轨道": "换轨道",
            }.get(status, "暂无")
        row.append(
            " " * max(1, width - row.cell_len - cell_len(status)) + status, color
        )
        return row
    row = Text(
        symbols(" ▸ ") if selected else "   ", style="on #213854" if selected else ""
    )
    row.append(GOALS[goal.key], f"bold {color}")
    count = f"{goal.done:>2}/{goal.target:<2}" if goal.target else symbols("  —  ")
    if width >= 40:
        size = width - 34
        filled = (
            int(size * min(goal.done, goal.target) / goal.target) if goal.target else 0
        )
        row.append("   ")
        row.append(symbols("━") * filled, color)
        row.append(symbols("─") * (size - filled), "#537190")
    row.append("  " + count, "bold" if goal.target else _MUTED)
    status = goal.status
    row.append(" " * max(1, width - row.cell_len - cell_len(status) - 1))
    row.append(
        status + " ",
        color if goal.target and (goal.exercise or not goal.remaining) else _MUTED,
    )
    return row


def format_plan(
    state: State,
    manifest: Manifest,
    *,
    today: date | None = None,
    width: int = 68,
    selected: str | None = None,
    compact: bool = False,
) -> Text:
    """命令行和终端界面共用一份计划。selected 指定当前可调整目标。"""
    today = today or date.today()
    goals = _plan(state, manifest, today)
    item = _next(goals)
    wide = width >= 48 and not compact
    gap = "\n\n" if wide else "\n"
    view = Text("今日学习计划")
    view.stylize("bold")
    day = f"{today:%m/%d}  周{'一二三四五六日'[today.weekday()]}"
    view.append(" " * max(1, width - view.cell_len - cell_len(day)))
    view.append(day, _MUTED)
    view.append(gap)
    done = sum(min(g.done, g.target) for g in goals)
    target = sum(g.target for g in goals)
    if target:
        view.append(f"计划进度  {done}/{target} 题", "bold #53dfc2")
        if wide:
            hint = (
                "挑战来自当前轨道或已学课题"
                if state.daily_goals["challenge"]
                else "各项目标独立计算"
            )
            if cell_len(f"计划进度  {done}/{target} 题    {hint}") <= width:
                view.append("    " + hint, _MUTED)
    else:
        view.append("所有目标已关闭", "#ffc474")
    for goal in goals:
        view.append(gap)
        view.append(_row(goal, width, goal.key == selected))
    view.append(gap)
    if item is not None:
        key, ex = item
        view.append(f"下一题  {GOALS[key]}\n", f"bold {_COLORS[key]}")
        exercise = Text(ex.id + "  ", _MUTED)
        exercise.append(ex.title, "bold")
        exercise.truncate(max(width, 1), overflow="ellipsis")
        view.append_text(exercise)
        if key == "review":
            view.append(
                "\n独立通过才计入今天的复习目标。"
                if width >= 32
                else "\n独立通过计入复习目标。",
                _MUTED,
            )
    elif target and done == target:
        view.append(symbols("✓ 今日计划已完成"), "#53dfc2")
    elif target:
        view.append(
            "暂无可安排的题目，可自由选课。"
            if width >= 30
            else "暂无题目，可自由选课。",
            _MUTED,
        )
    else:
        view.append(
            "调高任一目标即可启用计划。" if width >= 28 else "调高目标即可启用计划。",
            _MUTED,
        )
    if not compact and state.daily_goals["review"] and not goals[0].exercise:
        upcoming = state.upcoming_review(manifest, today=today)
        if upcoming:
            when, amount = upcoming
            label = (
                f"下次复习 {when} · {amount} 题"
                if width >= 30
                else f"复习 {when} {amount}题"
            )
            view.append("\n" + label, _MUTED)
    return view
