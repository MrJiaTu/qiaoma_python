"""命令行入口。

用法::

    qiaoma                     # 首次自动初始化，之后打开今日计划
    qiaoma start --path <dir>  # 指定学习目录并开始
    qiaoma tour                # 重看新手引导
    qiaoma doctor              # 检查安装与学习目录
    qiaoma learn               # 直接续学
    qiaoma route               # 查看各轨道的学习路径
    qiaoma plan --start        # 按计划练习
    qiaoma guide variables     # 查看变量与类型手册
    qiaoma review due --start  # 在独立副本中复习
    qiaoma init --path <dir>   # 创建学习工作区
    qiaoma backup --output <file.zip>  # 备份课程、答案、草稿与进度
    qiaoma restore <file.zip> --preview  # 只读校验并预览
    qiaoma restore <file.zip> --path <dir>  # 恢复到新目录
    qiaoma recover             # 预览上一次进度备份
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
import os
import sys
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from rich import get_console

from . import __version__
from .core.commands import command
from .core.display import PLAIN, symbols
from .core.manifest import (
    DIFFICULTIES,
    Exercise,
    has_reference,
    load_manifest,
    reference_code,
)
from .core.review import REVIEW_SOURCES
from .core.workspace import (
    init_workspace,
    selected_workspace,
    start_workspace,
    user_path,
)

if TYPE_CHECKING:
    from .core.state import State


def _suggest(label: str, *parts: str, workspace: str | Path | None = None) -> None:
    # Rich 自动换行会把长命令切成多行，复制到终端后参数丢失。
    print(label + command(*parts, workspace=workspace))


def _require_workspace(explicit: str | None) -> Path:
    workspace = selected_workspace(explicit)
    if workspace is None:
        if explicit is not None:
            get_console().print(
                "指定的学习目录无效。请核对 -w 后的路径，未切换到其他目录。"
            )
        else:
            _suggest("没有找到敲码工作区。首次使用请运行 ", "start")
        raise SystemExit(1)
    return workspace


def _cmd_init(args: argparse.Namespace) -> None:
    from rich.text import Text

    path = user_path(args.path).resolve()
    init_workspace(path)
    get_console().print(Text(f"工作区已就绪 · {path}", style="green"))
    _suggest("开始练习 · ", "start", workspace=path)


def _cmd_backup(args: argparse.Namespace) -> None:
    from rich.text import Text

    from .core.backup import backup_workspace

    workspace = _require_workspace(args.workspace)
    output = user_path(args.output).absolute()
    count = backup_workspace(workspace, output)
    get_console().print(
        Text(f"已备份 {count} 个文件 · {output}", style="green"), soft_wrap=True
    )
    get_console().print("备份包含你的代码和学习记录，请妥善保管。其他资料请另行复制。")


def _cmd_restore(args: argparse.Namespace) -> None:
    from rich.text import Text

    from .core.backup import inspect_backup, restore_workspace

    if args.workspace is not None:
        raise ValueError("校验和恢复只读取指定的备份文件，请移除 -w。")
    archive = user_path(args.archive)
    if args.preview:
        info = inspect_backup(archive)
        saved = "有" if info.has_previous else "无"
        progress = (
            f"通过 {info.completed}/{info.exercises} 题"
            if info.has_progress
            else f"共 {info.exercises} 题，尚无学习记录"
        )
        get_console().print(
            Text(
                f"备份校验通过 · {info.files} 个文件 · {info.drafts} 份草稿\n"
                f"{progress} · 上一份进度快照 {saved}\n"
                "仅预览，未恢复。校验无法确认备份来源，请只打开可信的备份。"
            )
        )
        return
    destination = user_path(args.path).absolute()
    count = restore_workspace(archive, destination)
    get_console().print(
        Text(f"已校验并恢复 {count} 个文件 · {destination}", style="green"),
        soft_wrap=True,
    )
    get_console().print("判题会运行目录中的代码，请只打开来自可信来源的备份。")
    _suggest("检查恢复结果 · ", "doctor", workspace=destination)
    _suggest("继续学习 · ", "start", workspace=destination)


def _cmd_recover(args: argparse.Namespace) -> None:
    from rich.text import Text

    from .core.backup import recover_progress

    workspace = _require_workspace(args.workspace)
    count, preserved = recover_progress(workspace, confirm=args.yes)
    if not args.yes:
        get_console().print(
            f"上次进度备份记录了 {count} 道已通过的题。尚未恢复，原文件不变。"
        )
        _suggest("确认恢复并保留损坏原件 · ", "recover", "--yes", workspace=workspace)
        return
    get_console().print(f"已恢复上一次进度，共 {count} 道已通过的题。答案文件不变。")
    if preserved:
        get_console().print(Text(f"已保留原件 · {preserved}"), soft_wrap=True)
    _suggest("继续学习 · ", "start", workspace=workspace)


def _cmd_update_course(args: argparse.Namespace) -> None:
    from rich.text import Text

    from .core.upgrade import update_course

    try:
        added, updated = update_course(_require_workspace(args.workspace))
    except (OSError, ValueError) as error:
        get_console().print(Text(f"课程升级失败 · {error}", style="red"))
        raise SystemExit(1) from error
    if added:
        get_console().print(
            f"课程已升级 · 新增 {added} 道实战练习，更新 {updated} 份原版题面或检查。"
        )
        get_console().print("答案和学习记录已保留。按 F4 进入实战轨道。")
    elif updated:
        get_console().print(
            f"课程已升级 · 更新 {updated} 份原版清单、题面或检查。答案和学习记录已保留。"
        )
    else:
        get_console().print("课程已是最新版。")


def _cmd_update_checks(args: argparse.Namespace) -> None:
    from rich.text import Text

    from .core.upgrade import update_checks

    try:
        updated, skipped = update_checks(_require_workspace(args.workspace))
    except OSError as error:
        get_console().print(Text(f"更新判题文件失败：{error}", style="red"))
        raise SystemExit(1) from error
    get_console().print(f"已更新 {updated} 个判题文件，跳过 {skipped} 个。")


def _cmd_list(args: argparse.Namespace) -> None:
    from rich import box
    from rich.table import Table
    from rich.text import Text

    from .core.state import State

    workspace = _require_workspace(args.workspace)
    manifest = load_manifest(workspace)
    state = State.load(workspace)
    if args.difficulty:
        exercises = [
            ex
            for ex in manifest.exercises
            if ex.difficulty == args.difficulty and state.is_unlocked(manifest, ex)
        ]
        get_console().print(f"{args.difficulty} · 已解锁 {len(exercises)} 题")
        for ex in exercises:
            mark = symbols("✓" if state.is_done(ex.id) else "·")
            get_console().print(Text(f"{mark}  {ex.id}  {ex.title}"))
        return
    table = Table(
        title=symbols("敲码 · 学习进度"),
        box=box.ASCII if PLAIN.get() else box.HEAVY_HEAD,
    )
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
    get_console().print(table)
    get_console().print(f"总进度：{done_all}/{len(manifest.exercises)}")


def _cmd_route(args: argparse.Namespace) -> None:
    from .core.pathway import format_route
    from .core.state import State

    workspace = _require_workspace(args.workspace)
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    get_console().print(format_route(state, manifest))
    if state.due_exercises(manifest):
        _suggest("先复习 · ", "review", "due", "--start", workspace=args.workspace)
    if state.resume_exercise(manifest):
        _suggest("接着学 · ", "learn", workspace=args.workspace)
    _suggest("自由选课 · ", "topics", workspace=args.workspace)


def _cmd_next(args: argparse.Namespace) -> None:
    from .core.state import State

    workspace = _require_workspace(args.workspace)
    exercise = State.load(workspace).resume_exercise(load_manifest(workspace))
    if exercise is None:
        get_console().print("所有题目都已完成，恭喜毕业！")
        _suggest("到期复习 · ", "review", "due", "--start", workspace=args.workspace)
        return
    label = f"  ·  {exercise.difficulty}" if exercise.difficulty else ""
    title = f"{exercise.id} {exercise.title}{label}"
    if sys.stdout.isatty():
        get_console().print(title, markup=False, highlight=False, style="bold")
    else:
        print(title)
    print(exercise.path(workspace))
    _suggest("检查：", "run", exercise.id, workspace=args.workspace)


def _cmd_stats(args: argparse.Namespace) -> None:
    from .core.state import State
    from .widgets.stats import format_report, format_stats

    workspace = _require_workspace(args.workspace)
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    get_console().print(format_stats(state.stats(manifest)))
    get_console().print(format_report(state, manifest))


def _cmd_guide(args: argparse.Namespace) -> None:
    from rich.text import Text

    from .core.handbook import format_lesson, handbook

    if args.topic:
        if args.topic not in handbook():
            _suggest("未找到该课题。查看目录 · ", "guide", workspace=args.workspace)
            raise SystemExit(1)
        get_console().print(format_lesson(args.topic))
        return
    _suggest("知识手册 · 示例  ", "guide", "variables", workspace=args.workspace)
    for key, lesson in handbook().items():
        get_console().print(Text(f"{key:<20} {lesson.topic.name}"))


def _cmd_plan(args: argparse.Namespace) -> None:
    from rich.text import Text

    from .core.plan import format_plan, next_item, set_goals
    from .core.state import State

    workspace = _require_workspace(args.workspace)
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    try:
        set_goals(state, new=args.new, review=args.review, challenge=args.challenge)
        state = state.refreshed()
    except ValueError as error:
        get_console().print(Text(str(error), style="red"))
        raise SystemExit(1) from error
    item = next_item(state, manifest)
    if args.start and item:
        from .app import QiaomaApp

        QiaomaApp(workspace, start_plan=True).run()
        return
    if sys.stdout.isatty() or "FORCE_COLOR" in os.environ:
        console = get_console()
        console.print(format_plan(state, manifest, width=min(console.width, 68)))
    else:
        from shutil import get_terminal_size

        width = min(get_terminal_size().columns, 68)
        print(format_plan(state, manifest, width=width).plain)
    if item:
        _suggest("按计划练习 · ", "plan", "--start", workspace=args.workspace)


def _cmd_review(args: argparse.Namespace) -> None:
    from rich.text import Text

    from .core.review import review_status
    from .core.state import State

    workspace = _require_workspace(args.workspace)
    state = State.load(workspace)
    manifest = load_manifest(workspace)
    exercises = state.review_exercises(manifest, args.source)
    mistakes = args.source == "mistakes"
    if not exercises and args.source == "due":
        get_console().print("今天没有到期的题目。")
        if upcoming := state.upcoming_review(manifest):
            get_console().print(f"下次复习 {upcoming[0]} · {upcoming[1]} 题")
        else:
            get_console().print("首次通过后，第二天开始复习。")
        return
    if not exercises and args.source == "targeted":
        get_console().print("暂时没有专项练习。有错题后会根据出错次数和课题推荐。")
        return
    if not exercises:
        if mistakes:
            get_console().print("错题本是空的。")
        else:
            _suggest(
                "收藏夹是空的。收藏示例 · ",
                "favorite",
                "variables01",
                workspace=args.workspace,
            )
        return
    if args.start:
        from .app import QiaomaApp

        QiaomaApp(workspace, review_source=args.source).run()
        return

    title = REVIEW_SOURCES[args.source]
    get_console().print(f"[bold]{title} · {len(exercises)} 题[/bold]")
    for exercise in exercises:
        row = Text(f"{exercise.id}  {exercise.title}")
        if args.source == "due":
            due = state.due_date(exercise.id)
            row.append(
                f"  ·  {state.mastery(exercise.id)}  ·  {review_status(due)}", "cyan"
            )
        if args.source == "targeted":
            row.append(
                f"  ·  {state.recommendation_reason(manifest, exercise)}", "cyan"
            )
        get_console().print(row)
    _suggest("开始复习：", "review", args.source, "--start", workspace=args.workspace)


def _require_exercise(args: argparse.Namespace) -> tuple[Path, State, Exercise]:
    """各单题命令共用同一套题号和解锁检查。"""
    from rich.text import Text

    from .core.state import State

    workspace = _require_workspace(args.workspace)
    manifest = load_manifest(workspace)
    try:
        exercise = manifest.exercise(args.exercise)
    except KeyError as error:
        get_console().print(Text(str(error), style="red"))
        raise SystemExit(1) from error
    state = State.load(workspace)
    message = state.lock_message(manifest, exercise)
    if message is not None:
        get_console().print(Text(message, style="red"))
        raise SystemExit(1)
    return workspace, state, exercise


def _cmd_favorite(args: argparse.Namespace) -> None:
    from rich.text import Text

    _, state, exercise = _require_exercise(args)
    with state.edit() as latest:
        added = latest.toggle_favorite(exercise.id)
    action = "已收藏" if added else "已取消收藏"
    get_console().print(Text(f"{action}：{exercise.id} {exercise.title}"))


def _cmd_hint(args: argparse.Namespace) -> None:
    from rich.text import Text

    _, state, exercise = _require_exercise(args)
    label = f"  ·  {exercise.difficulty}" if exercise.difficulty else ""
    get_console().print(Text(f"{exercise.id} {exercise.title}{label}", style="bold"))
    if args.level == 3 and has_reference(exercise):
        with state.edit() as latest:
            latest.record_help(exercise.id, 3)
        get_console().print("3 / 3  参考解答 · 只读", style="bold cyan")
        get_console().print(Text(reference_code(exercise)), soft_wrap=True)
        return
    count = len(exercise.hints)
    if not count:
        get_console().print("这道题没有提示。")
        return
    level = 1 if args.level is None else args.level
    if args.all:
        level = count
    if not 1 <= level <= count:
        get_console().print(f"提示级别应在 1 到 {count} 之间。")
        raise SystemExit(1)
    with state.edit() as latest:
        for i in range(1, level + 1):
            latest.record_help(exercise.id, min(i, 2))
    for i, hint in enumerate(exercise.hints[:level], 1):
        line = Text(f"提示 {i}: ", style="dim")
        line.append(hint, style="not dim")
        get_console().print(line)
    if level < count:
        _suggest(
            "下一条：",
            "hint",
            exercise.id,
            "--level",
            str(level + 1),
            workspace=args.workspace,
        )
    elif has_reference(exercise):
        _suggest(
            "主动查看参考解答 · ",
            "hint",
            exercise.id,
            "--level",
            "3",
            workspace=args.workspace,
        )


def _cmd_run(args: argparse.Namespace) -> None:
    from rich.text import Text

    from .core.review import review_status
    from .core.runner import run_check
    from .widgets.cases import format_cases

    workspace, state, exercise = _require_exercise(args)
    path = exercise.path(workspace)
    original = path.read_bytes()
    result = run_check(workspace, exercise)
    if result.counts_as_attempt:
        with state.edit() as latest:
            if path.read_bytes() != original:
                raise ValueError("检查期间答案已更改，本次未计入学习记录。请重新检查。")
            result.verify_sources(exercise.check_path(workspace), original)
            latest.record_result(
                exercise.id, result.status, difficulty=exercise.difficulty
            )
        state = latest
    styles = {"passed": "green", "failed": "red", "blocked": "yellow"}
    if result.cases:
        get_console().print(format_cases(result, width=get_console().width))
    if result.passed:
        due = state.due_date(exercise.id)
        get_console().print(f"{state.mastery(exercise.id)}  ·  {review_status(due)}")
        if due is None or due <= date.today():
            _suggest(
                "从初始题面复习 · ",
                "review",
                "due",
                "--start",
                workspace=args.workspace,
            )
    # 判题消息含学员代码输出，按纯文本渲染
    get_console().print(Text(result.message, style=styles[result.status]))
    if result.counts_as_attempt and not result.passed:
        _suggest(
            "已记入错题本 · 查看提示：", "hint", exercise.id, workspace=args.workspace
        )
    raise SystemExit(0 if result.passed else 1)


def _cmd_reset(args: argparse.Namespace) -> None:
    from .core.reset import AnswerChanged, reset_exercise

    workspace, _, exercise = _require_exercise(args)
    path = exercise.path(workspace)
    expected = path.read_bytes() if path.is_file() else None
    if not args.yes:
        answer = input(f"确定重置 {exercise.id}（修改过的代码先保存到 drafts）？[y/N] ")
        if answer.strip().lower() not in ("y", "yes"):
            get_console().print("已取消。")
            return
    try:
        source = reset_exercise(workspace, exercise, expected=expected)
    except AnswerChanged as error:
        raise ValueError("等待确认时练习文件已更改，已取消重置。") from error
    get_console().print(f"[green]已重置 · [/green]{exercise.id}")
    if expected and expected != source:
        get_console().print("已将重置前的代码保存在学习目录的 drafts 文件夹中。")


def _cmd_start(args: argparse.Namespace) -> None:
    from rich.text import Text

    path = getattr(args, "path", None)
    if path is not None and args.workspace is not None:
        raise ValueError(
            "请只选一种目录参数。-w 打开已有工作区，--path 可创建新工作区。"
        )
    workspace = (
        _require_workspace(args.workspace)
        if args.workspace is not None
        else start_workspace(Path(path) if path else None)
    )
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        from .core.state import State

        load_manifest(workspace)
        State.load(workspace)
        get_console().print(Text(f"学习工作区已就绪 · {workspace}"))
        target = workspace if args.workspace is not None or path else None
        _suggest("在交互式终端中启动 · ", "start", workspace=target)
        _suggest("查看下一题 · ", "next", workspace=target)
        return
    from .app import QiaomaApp

    QiaomaApp(
        workspace, show_plan=True, show_welcome=True if args.command == "tour" else None
    ).run()


def _cmd_doctor(args: argparse.Namespace) -> None:
    from .core.doctor import run_doctor

    workspace = selected_workspace(args.workspace)
    if args.workspace is not None and workspace is None:
        # 让自检指出所选目录缺少的文件，不能将其当作未初始化的新用户。
        workspace = user_path(args.workspace).resolve()
    report, healthy = run_doctor(workspace, show_commands=False)
    get_console().print(report)
    if not healthy:
        _suggest("处理以上问题后重新自检 · ", "doctor", workspace=args.workspace)
        raise SystemExit(1)
    _suggest("开始学习 · ", "start", workspace=args.workspace)


def _cmd_tui(args: argparse.Namespace, picker: bool) -> None:
    workspace = _require_workspace(args.workspace)
    from .app import QiaomaApp

    QiaomaApp(workspace, start_with_picker=picker).run()


class _Help(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        # argparse 创建子命令时显式传空前缀，用来生成不带「用法」的程序名。
        super().add_usage(
            usage, actions, groups, "用法  " if prefix is None else prefix
        )

    def start_section(self, heading):
        titles = {
            "positional arguments": "参数",
            "optional arguments": "选项",
            "options": "选项",
        }
        super().start_section(titles.get(heading, heading))


def _argument_advice(message: str) -> str:
    """解释常见误操作。其他 Python 版本或本地化消息保留诊断原文。"""
    if message.startswith("one of the arguments ") and "--preview" in message:
        return "请选择 --preview 只读预览，或用 --path 指定新学习目录。"
    if message.startswith("the following arguments are required: "):
        return "请补充必填参数 " + message.partition(": ")[2]
    if message.startswith("unrecognized arguments: "):
        extra = message.partition(": ")[2]
        if not extra.strip():
            return "出现多余的空参数，请检查引号。"
        if extra.partition(" ")[0] in ("--y", "--ye"):
            return "确认操作需完整写出 --yes，文件未更改。"
        if extra.startswith(("-w ", "--workspace ", "--workspace=")):
            return "学习目录请写在子命令之前，例如 -w 目录 next。"
        if extra.partition(" ")[0] == "--plain":
            return "字体兼容选项请写在子命令之前，例如 --plain start。"
        return "无法识别参数 " + extra
    if message.startswith("argument "):
        option, _, reason = message.removeprefix("argument ").partition(": ")
        if reason == "expected one argument":
            return f"请在 {option} 后面填写一个值。"
        if reason.startswith("invalid int value: "):
            return f"{option} 需要整数，收到的是 {reason.partition(': ')[2]}。"
        if reason.startswith("invalid choice: "):
            value, _, choices = reason.partition(": ")[2].partition(" (choose from ")
            if choices:
                return f"无法识别 {value}。可选值为 {choices.removesuffix(')')}。"
        if reason.startswith("not allowed with argument "):
            other = reason.removeprefix("not allowed with argument ")
            return f"{option} 和 {other} 不能同时使用。"
    return message


class _Parser(argparse.ArgumentParser):
    def __init__(self, **kwargs):
        # 子命令也要关闭缩写，否则 recover --y 会绕过预览直接恢复。
        super().__init__(
            **kwargs, allow_abbrev=False, add_help=False, formatter_class=_Help
        )
        self.add_argument("-h", "--help", action="help", help="显示帮助并退出")

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        hint = command(*self.prog.split()[1:], "--help")
        self.exit(2, f"敲码 · {_argument_advice(message)}\n查看帮助 · {hint}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="qiaoma",
        description="敲码 · 在终端里亲手写 Python。直接运行即可开始学习。",
        epilog="在命令后加 --help 查看具体用法，如 backup --help。",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
        help="查看版本",
    )
    parser.add_argument(
        "--workspace", "-w", metavar="目录", help="指定已有学习目录，放在子命令之前"
    )
    parser.add_argument(
        "--plain",
        action="store_true",
        help="用简单边框和符号兼容缺字字体，放在子命令之前",
    )
    sub = parser.add_subparsers(dest="command", title="学习命令", metavar="命令")

    p_start = sub.add_parser("start", help="自动准备学习目录，首次进入新手引导")
    p_start.add_argument(
        "--path",
        metavar="目录",
        help="新建或打开指定学习目录，默认使用当前工作区或 ~/.qiaoma",
    )
    p_start.set_defaults(func=_cmd_start)
    sub.add_parser("tour", help="重看交互式新手引导").set_defaults(func=_cmd_start)
    sub.add_parser("doctor", help="检查安装、终端、判题和学习工作区").set_defaults(
        func=_cmd_doctor
    )

    p_init = sub.add_parser("init", help="创建学习工作区")
    p_init.add_argument(
        "--path",
        metavar="目录",
        required=True,
        help="工作区目录，例如 ~/qiaoma-workspace",
    )
    p_init.set_defaults(func=_cmd_init)

    backup = sub.add_parser("backup", help="备份题面、检查、草稿和学习进度")
    backup.add_argument(
        "--output", metavar="文件", required=True, help="学习目录外的新 ZIP 文件"
    )
    backup.set_defaults(func=_cmd_backup)
    restore = sub.add_parser("restore", help="校验可信的工作区备份并恢复到新目录")
    restore.add_argument("archive", metavar="备份文件", help="敲码生成的工作区 ZIP")
    mode = restore.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--preview", action="store_true", help="只读检查 ZIP 和进度，不写入文件"
    )
    mode.add_argument("--path", metavar="目录", help="尚未创建的新学习目录")
    restore.set_defaults(func=_cmd_restore)
    recover = sub.add_parser("recover", help="预览本地进度备份，恢复损坏或丢失的记录")
    recover.add_argument("--yes", action="store_true", help="确认恢复并保留损坏原件")
    recover.set_defaults(func=_cmd_recover)

    p_update = sub.add_parser("update-checks", help="更新未被修改的原版判题文件")
    p_update.set_defaults(func=_cmd_update_checks)

    p_course = sub.add_parser("update-course", help="升级标准课程，保留答案和学习进度")
    p_course.set_defaults(func=_cmd_update_course)

    p_learn = sub.add_parser("learn", help="跳过计划，直接续学")
    p_learn.set_defaults(func=lambda a: _cmd_tui(a, picker=False))

    p_plan = sub.add_parser("plan", help="查看或调整今日学习计划")
    for key, name in (("new", "新题"), ("review", "复习"), ("challenge", "挑战")):
        p_plan.add_argument(
            "--" + key, type=int, metavar="题数", help=f"{name}目标 0–99，0 关闭"
        )
    p_plan.add_argument("--start", action="store_true", help="按计划开始练习")
    p_plan.set_defaults(func=_cmd_plan)

    p_guide = sub.add_parser("guide", help="查看知识手册目录或指定课题")
    p_guide.add_argument(
        "topic", nargs="?", metavar="课题", help="课题编号，例如 variables"
    )
    p_guide.set_defaults(func=_cmd_guide)

    p_topics = sub.add_parser("topics", help="打开交互式课程地图")
    p_topics.set_defaults(func=lambda a: _cmd_tui(a, picker=True))

    p_list = sub.add_parser("list", help="查看学习进度")
    p_list.add_argument(
        "--difficulty", choices=DIFFICULTIES, help="按难度查看已解锁题目"
    )
    p_list.set_defaults(func=_cmd_list)

    sub.add_parser("route", help="查看各轨道的学习建议、进度和下一题").set_defaults(
        func=_cmd_route
    )

    p_next = sub.add_parser("next", help="查看下一道可做的题目和文件路径")
    p_next.set_defaults(func=_cmd_next)

    p_stats = sub.add_parser("stats", help="查看学习统计、连续打卡和成就")
    p_stats.set_defaults(func=_cmd_stats)

    p_favorite = sub.add_parser("favorite", help="收藏或取消收藏一道题")
    p_favorite.add_argument(
        "exercise", metavar="题号", help="题目编号，例如 variables01"
    )
    p_favorite.set_defaults(func=_cmd_favorite)

    p_review = sub.add_parser("review", help="复习错题、收藏或专项练习")
    p_review.add_argument(
        "source",
        choices=list(REVIEW_SOURCES),
        nargs="?",
        default="mistakes",
        help="mistakes 错题本（默认），favorites 收藏夹，targeted 专项练习，due 到期复习",
    )
    p_review.add_argument("--start", action="store_true", help="在终端中开始复习")
    p_review.set_defaults(func=_cmd_review)

    p_hint = sub.add_parser("hint", help="打印某题的提示")
    p_hint.add_argument("exercise", metavar="题号", help="题目编号，例如 variables01")
    hints = p_hint.add_mutually_exclusive_group()
    hints.add_argument(
        "--level",
        metavar="级别",
        type=int,
        # 保持 None，以便旧版 argparse 也能识别 --level 1 与 --all 的冲突。
        help="1 思路（默认），2 前两级提示，3 主动查看参考解答",
    )
    hints.add_argument(
        "--all", action="store_true", help="显示所有提示，不展示参考解答"
    )
    p_hint.set_defaults(func=_cmd_hint)

    p_run = sub.add_parser("run", help="运行某题的检查")
    p_run.add_argument("exercise", metavar="题号", help="题目编号，例如 variables01")
    p_run.set_defaults(func=_cmd_run)

    p_reset = sub.add_parser("reset", help="重置某题为原始内容")
    p_reset.add_argument("exercise", metavar="题号", help="题目编号，例如 variables01")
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
    token = PLAIN.set(args.plain)
    try:
        if getattr(args, "path", None) == "":
            raise ValueError("请用 --path 指定非空的学习目录。")
        if args.command == "init" and args.workspace is not None:
            raise ValueError("初始化学习目录只需使用 init --path，请移除 -w。")
        if args.command is None:
            _cmd_start(args)
        else:
            args.func(args)
    except KeyboardInterrupt:
        get_console().print("敲码 · 已中断当前操作。")
        raise SystemExit(130) from None
    except EOFError as error:
        get_console().print("未收到确认，已取消，文件不变。")
        raise SystemExit(1) from error
    except (OSError, ValueError) as error:
        from rich.text import Text

        from .core.state import StateReadError

        get_console().print(Text(f"敲码 · {error}", style="red"))
        if isinstance(error, StateReadError) and args.command not in {
            "restore",
            "recover",
        }:
            target = args.workspace or getattr(args, "path", None)
            _suggest("检查学习目录 · ", "doctor", workspace=target)
            _suggest("预览上一次进度 · ", "recover", workspace=target)
        raise SystemExit(1) from error
    finally:
        PLAIN.reset(token)


if __name__ == "__main__":  # pragma: no cover
    main(sys.argv[1:])
