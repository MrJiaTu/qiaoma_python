"""依据实际课程和已完成题目生成学习路径，不保存新的进度字段。"""

from __future__ import annotations

from datetime import date

from rich.text import Text

from .display import symbols
from .manifest import Exercise, Manifest
from .state import State

_FOCUS = {
    "初级": "从变量、分支和循环开始，再练函数、文件和类。",
    "中级": "练习迭代、装饰器和异步，理解代码的执行顺序。",
    "算法": "先手算示例，再用空输入和重复值检验实现。",
    "面试": "写出解法后，试着解释边界条件和思路。",
    "实战": "把学过的语法用在记账、成绩分析和文件整理中。",
}


def position(manifest: Manifest, exercise: Exercise) -> str:
    """只展示当前可做题的课题和题序。"""
    topic = next(t for t in manifest.topics if t.id == exercise.topic)
    siblings = manifest.exercises_for(topic.id)
    step = siblings.index(exercise) + 1
    return f"{topic.name} · 第 {step}/{len(siblings)} 题"


def format_route(
    state: State, manifest: Manifest, *, today: date | None = None
) -> Text:
    today = today or date.today()
    track_ids = {topic.id: topic.track for topic in manifest.topics}
    tracks: dict[str, list[Exercise]] = {name: [] for name in track_ids.values()}
    for ex in manifest.exercises:
        tracks[track_ids[ex.topic]].append(ex)
    resume = state.resume_exercise(manifest)
    view = Text("学习路径", "bold")
    for i, (name, exercises) in enumerate(tracks.items(), 1):
        done = sum(ex.id in state.completed for ex in exercises)
        focus = next((ex for ex in exercises if ex.id not in state.completed), None)
        if resume and track_ids[resume.topic] == name:
            focus = resume
        view.append(
            f"\n\n{i:02d}  {name or '课程'}  {done}/{len(exercises)}", "bold #87bfff"
        )
        if focus is None:
            view.append(symbols("  ✓ 已完成"), "#53dfc2")
            continue
        if name in _FOCUS:
            view.append("\n    " + _FOCUS[name], "#a2b8d2")
        label = "续学" if focus == resume else "可从这里开始"
        view.append(f"\n    {label} · {position(manifest, focus)}", "#53dfc2")
        view.append(f"\n    {focus.id}  {focus.title}")
    if resume is None:
        view.append("\n\n全课已完成，可按复习日程巩固。", "#53dfc2")
    due = state.due_exercises(manifest, today=today)
    if due:
        view.append(f"\n\n今天待复习 {len(due)} 题，先复习 {due[0].id}。", "#ffc474")
    elif upcoming := state.upcoming_review(manifest, today=today):
        view.append(f"\n\n下次复习 {upcoming[0]} · {upcoming[1]} 题", "#87bfff")
    else:
        view.append("\n\n首次通过后，第二天开始复习。", "#a2b8d2")
    return view
