"""命令行入口。

用法::

    qiaoma                     # 首次自动初始化，之后打开今日计划
    qiaoma start --path <dir>  # 指定学习目录并开始
    qiaoma tour                # 重看新手引导
    qiaoma doctor              # 检查安装与学习目录
    qiaoma learn               # 直接续学
    qiaoma plan --start        # 按计划练习
    qiaoma guide variables     # 查看变量与类型手册
    qiaoma review due --start  # 在独立副本中复习
    qiaoma init --path <dir>   # 创建学习工作区
    qiaoma update-course       # 更新课程清单并添加实战练习
    qiaoma update-checks       # 更新未被修改的原版判题文件
    qiaoma topics              # 打开课程地图
    qiaoma stats               # 查看打卡与成就
    qiaoma favorite variables01  # 收藏或取消收藏
    qiaoma review --start      # 复习错题
    qiaoma list                # 查看各课题进度
    qiaoma next                # 查看下一道可做的题
    qiaoma hint variables01    # 打印某题提示
    qiaoma run variables01     # 运行某题检查
    qiaoma reset variables01 --yes   # 重置某题
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.text import Text

from . import __version__
from .core.manifest import (
    DIFFICULTIES,
    Exercise,
    has_reference,
    load_manifest,
    reference_code,
)
from .core.reset import reset_exercise
from .core.runner import run_check
from .core.state import State
from .core.upgrade import update_checks, update_course
from .core.workspace import find_workspace, init_workspace, start_workspace
from .widgets.cases import format_cases

console = Console()


def _require_workspace(explicit: str | None) -> Path:
    workspace = find_workspace(
        Path(explicit).expanduser() if explicit else None, use_home=not explicit
    )
    if workspace is None:
        console.print(
            "[red]没有找到敲码工作区。[/red]首次使用请运行 qiaoma start，或用 -w 指定已有的学习目录。"
        )
        raise SystemExit(1)
    return workspace


def _cmd_init(args: argparse.Namespace) -> None:
    path = Path(args.path).expanduser()
    init_workspace(path)
    console.print(Text(f"工作区已就绪 · {path.resolve()}", style="green"))
    console.print(
        Text(f'进入学习工作区后运行 qiaoma，或执行 qiaoma -w "{path.resolve()}"')
    )


def _upgrade_workspace(args: argparse.Namespace) -> Path:
    workspace = _require_workspace(args.workspace)
    # 显式路径无效时不能更新自动回退的主目录工作区。
    if args.workspace and not Path(
        args.workspace
    ).expanduser().resolve().is_relative_to(workspace):
        console.print("[red]指定路径不在学习工作区内。[/red]")
        raise SystemExit(1)
    return workspace


def _cmd_update_course(args: argparse.Namespace) -> None:
    try:
        added, updated = update_course(_upgrade_workspace(args))
    except (OSError, ValueError) as error:
        console.print(Text(f"课程升级失败 · {error}", style="red"))
        raise SystemExit(1) from error
    if added:
        console.print(
            f"课程已升级 · 新增 {added} 道实战练习，更新 {updated} 份原版题面或检查。"
        )
        console.print("答案和学习记录已保留。按 F4 进入实战轨道。")
    elif updated:
        console.print(
            f"课程已升级 · 更新 {updated} 份原版题面或检查。答案和学习记录已保留。"
        )
    else:
        console.print("课程已是最新版。")


def _cmd_update_checks(args: argparse.Namespace) -> None:
    try:
        updated, skipped = update_checks(_upgrade_workspace(args))
    except OSError as error:
        console.print(Text(f"更新判题文件失败：{error}", style="red"))
        raise SystemExit(1) from error
    console.print(f"已更新 {updated} 个判题文件，跳过 {skipped} 个。")


def _cmd_list(args: argparse.Namespace) -> None:
    workspace = _require_workspace(args.workspace)
    manifest = load_manifest(workspace)
    state = State.load(workspace)
    if args.difficulty:
        exercises = [
            ex
            for ex in manifest.exercises
            if ex.difficulty == args.difficulty and state.is_unlocked(manifest, ex)
        ]
        console.print(f"{args.difficulty} · 已解锁 {len(exercises)} 题")
        for ex in exercises:
            mark = "✓" if state.is_done(ex.id) else "·"
            console.print(Text(f"{mark}  {ex.id}  {ex.title}"))
        return
    table = Table(title="敲码 · 学习进度")
    table.add_column("轨道")
    table.add_column("课题")
    table.add_column("进度")
    table.add_column("状态")
    for topic in manifest.topics:
        done, total = state.topic_progress(manifest, topic.id)
        status = (
            "[green]已完成[/green]" if done == total else "进行中" if done else "未开始"
        )
        table.add_row(topic.track, topic.name, f"{done}/{total}", status)
    done_all = sum(1 for e in manifest.exercises if state.is_done(e.id))
    console.print(table)
    console.print(f"总进度：{done_all}/{len(manifest.exercises)}")


def _cmd_next(args: argparse.Namespace) -> None:
    workspace = _require_workspace(args.workspace)
    exercise = State.load(workspace).resume_exercise(load_manifest(workspace))
    if exercise is None:
        console.print("所有题目都已完成，恭喜毕业！")
        return
    label = f"  ·  {exercise.difficulty}" if exercise.difficulty else ""
    console.print(Text(f"{exercise.id} {exercise.title}{label}", style="bold"))
    console.print(Text(str(exercise.path(workspace))), soft_wrap=True)
    console.print(f"检查：qiaoma run {exercise.id}", markup=False)


def _cmd_stats(args: argparse.Namespace) -> None:
    from .widgets.stats import format_report, format_stats

    workspace = _require_workspace(args.workspace)
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    console.print(format_stats(state.stats(manifest)))
    console.print(format_report(state, manifest))


def _cmd_guide(args: argparse.Namespace) -> None:
    from .core.handbook import format_lesson, handbook

    if args.topic:
        if args.topic not in handbook():
            console.print("未找到该课题。运行 qiaoma guide 查看目录。")
            raise SystemExit(1)
        console.print(format_lesson(args.topic))
        return
    console.print("知识手册 · qiaoma guide 课题编号", style="bold cyan")
    for key, lesson in handbook().items():
        console.print(Text(f"{key:<20} {lesson.topic.name}"))


def _cmd_plan(args: argparse.Namespace) -> None:
    from .core.plan import format_plan, next_item, set_goals

    workspace = _require_workspace(args.workspace)
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    try:
        set_goals(state, new=args.new, review=args.review, challenge=args.challenge)
    except ValueError as error:
        console.print(Text(str(error), style="red"))
        raise SystemExit(1) from error
    if args.start and next_item(state, manifest):
        from .app import QiaomaApp

        QiaomaApp(workspace, start_plan=True).run()
        return
    console.print(format_plan(state, manifest, width=min(console.width, 68)))
    if next_item(state, manifest):
        console.print("按计划练习 · qiaoma plan --start")


def _cmd_review(args: argparse.Namespace) -> None:
    workspace = _require_workspace(args.workspace)
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    exercises = state.review_exercises(manifest, args.source)
    mistakes = args.source == "mistakes"
    if not exercises and args.source == "due":
        console.print("今天没有到期的题目。")
        return
    if not exercises and args.source == "targeted":
        console.print("暂时没有专项练习。有错题后会根据出错次数和课题推荐。")
        return
    if not exercises:
        console.print(
            "错题本是空的。"
            if mistakes
            else "收藏夹是空的。用 qiaoma favorite 题号 收藏。"
        )
        return
    if args.start:
        from .app import QiaomaApp

        QiaomaApp(workspace, review_source=args.source).run()
        return

    title = {
        "due": "到期复习",
        "mistakes": "错题本",
        "favorites": "收藏夹",
        "targeted": "专项练习",
    }[args.source]
    console.print(f"[bold]{title} · {len(exercises)} 题[/bold]")
    for exercise in exercises:
        row = Text(f"{exercise.id}  {exercise.title}")
        if args.source == "due":
            due = state.due_date(exercise.id)
            row.append(
                f"  ·  {state.mastery(exercise.id)}  ·  {due or '待安排'}", "cyan"
            )
        if args.source == "targeted":
            row.append(
                f"  ·  {state.recommendation_reason(manifest, exercise)}", "cyan"
            )
        console.print(row)
    console.print(f"开始复习：qiaoma review {args.source} --start")


def _require_exercise(args: argparse.Namespace) -> tuple[Path, State, Exercise]:
    """各单题命令共用同一套题号和解锁检查。"""
    workspace = _require_workspace(args.workspace)
    manifest = load_manifest(workspace)
    try:
        exercise = manifest.exercise(args.exercise)
    except KeyError as error:
        console.print(Text(str(error), style="red"))
        raise SystemExit(1) from error
    state = State.load(workspace)
    message = state.lock_message(manifest, exercise)
    if message is not None:
        console.print(Text(message, style="red"))
        raise SystemExit(1)
    return workspace, state, exercise


def _cmd_favorite(args: argparse.Namespace) -> None:
    _, state, exercise = _require_exercise(args)
    added = state.toggle_favorite(exercise.id)
    state.save()
    action = "已收藏" if added else "已取消收藏"
    console.print(Text(f"{action}：{exercise.id} {exercise.title}"))


def _cmd_hint(args: argparse.Namespace) -> None:
    _, state, exercise = _require_exercise(args)
    label = f"  ·  {exercise.difficulty}" if exercise.difficulty else ""
    console.print(Text(f"{exercise.id} {exercise.title}{label}", style="bold"))
    if args.level == 3 and has_reference(exercise):
        state.record_help(exercise.id, 3)
        state.save()
        console.print("3 / 3  参考解答 · 只读", style="bold cyan")
        console.print(Text(reference_code(exercise)), soft_wrap=True)
        return
    count = len(exercise.hints)
    if not count:
        console.print("这道题没有提示。")
        return
    level = count if args.all else args.level
    if not 1 <= level <= count:
        console.print(f"提示级别应在 1 到 {count} 之间。")
        raise SystemExit(1)
    for i, hint in enumerate(exercise.hints[:level], 1):
        state.record_help(exercise.id, min(i, 2))
        line = Text(f"提示 {i}: ", style="dim")
        line.append(hint, style="not dim")
        console.print(line)
    state.save()
    if level < count:
        console.print(
            f"下一条：qiaoma hint {exercise.id} --level {level + 1}", markup=False
        )
    elif has_reference(exercise):
        console.print(
            f"主动查看参考解答 · qiaoma hint {exercise.id} --level 3", markup=False
        )


def _cmd_run(args: argparse.Namespace) -> None:
    workspace, _, exercise = _require_exercise(args)
    result = run_check(workspace, exercise)
    if result.counts_as_attempt:
        state = State.load(workspace)
        state.record_result(exercise.id, result.status, difficulty=exercise.difficulty)
        state.save()
    styles = {"passed": "green", "failed": "red", "blocked": "yellow"}
    if result.cases:
        console.print(format_cases(result))
    if result.passed:
        console.print(
            f"{state.mastery(exercise.id)}  ·  下次复习 {state.due_date(exercise.id) or '待安排'}"
        )
    # 判题消息含学员代码输出，按纯文本渲染
    console.print(Text(result.message, style=styles[result.status]))
    if result.counts_as_attempt and not result.passed:
        console.print(
            f"已记入错题本 · 查看提示：qiaoma hint {exercise.id}", markup=False
        )
    raise SystemExit(0 if result.passed else 1)


def _cmd_reset(args: argparse.Namespace) -> None:
    workspace, _, exercise = _require_exercise(args)
    if not args.yes:
        answer = input(f"确定重置 {exercise.id}（当前修改会丢失）？[y/N] ")
        if answer.strip().lower() not in ("y", "yes"):
            console.print("已取消。")
            return
    reset_exercise(workspace, exercise)
    console.print(f"[green]已重置：[/green]{exercise.id}")


def _cmd_start(args: argparse.Namespace) -> None:
    path = getattr(args, "path", None)
    if path and args.workspace:
        raise ValueError(
            "请只选一种目录参数。-w 打开已有工作区，--path 可创建新工作区。"
        )
    workspace = (
        _require_workspace(args.workspace)
        if args.workspace
        else start_workspace(Path(path) if path else None)
    )
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        console.print(Text(f"学习工作区已就绪 · {workspace}"))
        console.print("请在交互式终端中打开 qiaoma，或用 qiaoma next 查看下一题。")
        return
    from .app import QiaomaApp

    state = State.load(workspace)
    first = not state.welcome_seen and not state.completed and not state.current_id
    QiaomaApp(
        workspace, show_plan=True, show_welcome=first or args.command == "tour"
    ).run()


def _cmd_doctor(args: argparse.Namespace) -> None:
    from .core.doctor import run_doctor

    if args.workspace:
        path = Path(args.workspace).expanduser().resolve()
        workspace = find_workspace(path, use_home=False) or path
    else:
        workspace = find_workspace()
    report, healthy = run_doctor(workspace)
    console.print(report)
    if not healthy:
        raise SystemExit(1)


def _cmd_tui(args: argparse.Namespace, picker: bool) -> None:
    workspace = _require_workspace(args.workspace)
    from .app import QiaomaApp

    QiaomaApp(workspace, start_with_picker=picker).run()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qiaoma",
        description="敲码：在终端里手敲 Python 代码学习",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "--workspace", "-w", default=None, help="指定工作区目录（默认自动探测）"
    )
    sub = parser.add_subparsers(dest="command")

    p_start = sub.add_parser("start", help="自动准备学习目录，首次进入新手引导")
    p_start.add_argument(
        "--path", help="新建或打开指定学习目录，默认使用当前工作区或 ~/.qiaoma"
    )
    p_start.set_defaults(func=_cmd_start)
    sub.add_parser("tour", help="重看交互式新手引导").set_defaults(func=_cmd_start)
    sub.add_parser("doctor", help="检查安装、终端、判题和学习工作区").set_defaults(
        func=_cmd_doctor
    )

    p_init = sub.add_parser("init", help="创建学习工作区")
    p_init.add_argument(
        "--path", required=True, help="工作区目录，例如 ~/qiaoma-workspace"
    )
    p_init.set_defaults(func=_cmd_init)

    p_update = sub.add_parser("update-checks", help="更新未被修改的原版判题文件")
    p_update.set_defaults(func=_cmd_update_checks)

    p_course = sub.add_parser("update-course", help="升级标准课程，保留答案和学习进度")
    p_course.set_defaults(func=_cmd_update_course)

    p_learn = sub.add_parser("learn", help="跳过计划，直接续学")
    p_learn.set_defaults(func=lambda a: _cmd_tui(a, picker=False))

    p_plan = sub.add_parser("plan", help="查看或调整今日学习计划")
    for key, name in (("new", "新题"), ("review", "复习"), ("challenge", "挑战")):
        p_plan.add_argument("--" + key, type=int, help=f"{name}目标 0–99，0 关闭")
    p_plan.add_argument("--start", action="store_true", help="按计划开始练习")
    p_plan.set_defaults(func=_cmd_plan)

    p_guide = sub.add_parser("guide", help="查看知识手册目录或指定课题")
    p_guide.add_argument("topic", nargs="?", help="课题编号，例如 variables")
    p_guide.set_defaults(func=_cmd_guide)

    p_topics = sub.add_parser("topics", help="打开交互式课程地图")
    p_topics.set_defaults(func=lambda a: _cmd_tui(a, picker=True))

    p_list = sub.add_parser("list", help="查看学习进度")
    p_list.add_argument(
        "--difficulty", choices=DIFFICULTIES, help="按难度查看已解锁题目"
    )
    p_list.set_defaults(func=_cmd_list)

    p_next = sub.add_parser("next", help="查看下一道可做的题目和文件路径")
    p_next.set_defaults(func=_cmd_next)

    p_stats = sub.add_parser("stats", help="查看学习统计、连续打卡和成就")
    p_stats.set_defaults(func=_cmd_stats)

    p_favorite = sub.add_parser("favorite", help="收藏或取消收藏一道题")
    p_favorite.add_argument("exercise", help="题目编号，例如 variables01")
    p_favorite.set_defaults(func=_cmd_favorite)

    p_review = sub.add_parser("review", help="复习错题、收藏或专项练习")
    p_review.add_argument(
        "source",
        choices=["mistakes", "favorites", "targeted", "due"],
        nargs="?",
        default="mistakes",
        help="mistakes 错题本（默认），favorites 收藏夹，targeted 专项练习，due 到期复习",
    )
    p_review.add_argument("--start", action="store_true", help="在终端中开始复习")
    p_review.set_defaults(func=_cmd_review)

    p_hint = sub.add_parser("hint", help="打印某题的提示")
    p_hint.add_argument("exercise", help="题目编号，例如 variables01")
    hints = p_hint.add_mutually_exclusive_group()
    hints.add_argument(
        "--level",
        type=int,
        default=1,
        help="1 思路（默认），2 前两级提示，3 主动查看参考解答",
    )
    hints.add_argument(
        "--all", action="store_true", help="显示所有提示，不展示参考解答"
    )
    p_hint.set_defaults(func=_cmd_hint)

    p_run = sub.add_parser("run", help="运行某题的检查")
    p_run.add_argument("exercise", help="题目编号，例如 variables01")
    p_run.set_defaults(func=_cmd_run)

    p_reset = sub.add_parser("reset", help="重置某题为原始内容")
    p_reset.add_argument("exercise", help="题目编号，例如 variables01")
    p_reset.add_argument("--yes", action="store_true", help="跳过确认")
    p_reset.set_defaults(func=_cmd_reset)

    return parser


def main(argv: list[str] | None = None) -> None:
    # Windows 重定向到文件或管道时默认代码页可能不支持中文、勾号和进度条。
    for output in (sys.stdout, sys.stderr):
        if output and not output.isatty() and hasattr(output, "reconfigure"):
            try:
                "敲码 ✓ ─".encode(output.encoding)
            except (LookupError, UnicodeEncodeError):
                output.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command is None:
            _cmd_start(args)
        else:
            args.func(args)
    except (OSError, ValueError) as error:
        console.print(Text(f"敲码 · {error}", style="red"))
        raise SystemExit(1) from error


if __name__ == "__main__":  # pragma: no cover
    main(sys.argv[1:])
