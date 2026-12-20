"""环境自检。工作区只读取清单和进度，判题始终使用临时目录中的内置样例。"""

from __future__ import annotations

import os
import platform
import shutil
import sys
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryDirectory

from rich.text import Text

from .. import __version__
from .handbook import handbook
from .manifest import Exercise, Manifest, load_manifest
from .runner import run_check
from .state import State
from .workspace import packaged_curriculum

# 自检不能把解码错误、异常中的文件内容或用户路径带入报告。
_DATA_ERRORS = (
    OSError,
    ValueError,
    TypeError,
    KeyError,
    AttributeError,
    RecursionError,
)


class _Report:
    def __init__(self) -> None:
        self.ok = True
        self.text = Text()
        self.text.append(" >_ 敲码 ", "bold #0b1322 on #53dfc2")
        self.text.append(f"  环境自检  ·  v{__version__}\n", "bold cyan")

    def row(self, name: str, message: str, status: bool | None = True) -> None:
        if status is False:
            self.ok = False
        icon, color = {
            True: ("✓", "green"),
            False: ("×", "red"),
            None: ("·", "yellow"),
        }[status]
        self.text.append(f"\n {icon}  {name}   ", f"bold {color}")
        self.text.append(message)


def _environment(report: _Report, encoding: str) -> None:
    system = platform.system()
    report.row(
        "运行环境",
        f"Python {platform.python_version()}  ·  {'macOS' if system == 'Darwin' else system}",
    )
    dependencies = ["Textual", "Rich", "Pygments"]
    if sys.version_info < (3, 11):
        dependencies.append("tomli")
    versions = []
    missing = []
    for name in dependencies:
        try:
            versions.append(f"{name} {metadata.version(name)}")
        except (metadata.PackageNotFoundError, OSError, ValueError):
            missing.append(name)
    if missing:
        report.row(
            "依赖版本",
            "缺少 " + "、".join(missing) + "，请在当前环境重新安装敲码。",
            False,
        )
    else:
        report.row("依赖版本", "  ·  ".join(versions))

    if not sys.stdout or not sys.stdout.isatty():
        report.row("终端显示", f"{encoding}  ·  输出已重定向，跳过窗口尺寸检测。", None)
    else:
        width, height = shutil.get_terminal_size()
        detail = f"{encoding}  ·  {width} × {height}"
        if encoding not in ("UTF-8", "UTF8"):
            report.row("终端显示", detail + "  ·  中文乱码时请使用 UTF-8 终端。", None)
        elif width < 80 or height < 24:
            report.row("终端显示", detail + "  ·  建议至少 80 列、24 行。", None)
        else:
            report.row("终端显示", detail)


def _manifest(root: Path) -> Manifest:
    course = load_manifest(root)
    topics = {t.id for t in course.topics}
    ids = {e.id for e in course.exercises}
    if (
        not ids
        or len(ids) != len(course.exercises)
        or len(topics) != len(course.topics)
        or {e.topic for e in course.exercises} != topics
        or any(
            not isinstance(key, str)
            or not key
            or key in {".", ".."}
            or any(char in key for char in "/\\:")
            for key in ids | topics
        )
    ):
        raise ValueError("课程编号缺失或重复")
    return course


def _files_available(root: Path, course: Manifest, *, bundled: bool) -> bool:
    for ex in course.exercises:
        paths = [ex.path(root), ex.check_path(root)]
        if bundled:
            paths.append(root / "solutions" / ex.topic / f"{ex.id}.py")
        elif not os.access(ex.path(root), os.W_OK):
            return False
        if not all(p.is_file() and os.access(p, os.R_OK) for p in paths):
            return False
    return True


def _course(report: _Report) -> None:
    root = packaged_curriculum()
    try:
        course = _manifest(root)
        complete = _files_available(root, course, bundled=True) and set(handbook()) == {
            t.id for t in course.topics
        }
    except _DATA_ERRORS:
        complete = False
    if complete:
        report.row(
            "内置课程",
            f"{len(course.topics)} 个课题  ·  {len(course.exercises)} 道练习  ·  手册与解答齐全",
        )
    else:
        report.row("内置课程", "安装文件缺失或损坏，请重新安装敲码。", False)


def _judge(report: _Report) -> None:
    try:
        with TemporaryDirectory(prefix="qiaoma sample ") as folder:
            root = Path(folder)
            sample = Exercise("sample", "demo")
            script, check = sample.path(root), sample.check_path(root)
            script.parent.mkdir(parents=True)
            check.parent.mkdir(parents=True)
            script.write_text('message = "敲码" * 2\n', encoding="utf-8")
            check.write_text('assert message == "敲码敲码"\n', encoding="utf-8")
            passed = run_check(root, sample).passed
    except (OSError, UnicodeError):
        passed = False
    if passed:
        report.row("判题引擎", "内置样例通过  ·  临时目录已清理")
    else:
        report.row(
            "判题引擎",
            "样例未通过，请检查临时目录权限和 Python 子进程是否可用。",
            False,
        )


def _workspace(report: _Report, root: Path, *, show_commands: bool) -> None:
    try:
        course = _manifest(root)
    except _DATA_ERRORS:
        report.row(
            "学习目录",
            "工作区 info.toml 缺失或无效，请核对目录或从备份恢复清单。",
            False,
        )
        return

    try:
        if not os.access(root, os.W_OK):
            report.row("学习目录", "工作区不可写，请检查目录权限。", False)
        elif not _files_available(root, course, bundled=False):
            report.row(
                "学习目录",
                "请核对读写权限。进入标准工作区后用 qiaoma init --path . 补齐文件。"
                if show_commands
                else "请核对读写权限。标准课程可用 init --path 指定原学习目录补齐文件。",
                False,
            )
        else:
            report.row("学习目录", f"{len(course.exercises)} 道题的练习与检查文件可用")
    except _DATA_ERRORS:
        report.row("学习目录", "请检查课题编号和目录权限。", False)

    try:
        state = State.load(root)
        state.stats(course)
        recorded = (root / "state.json").exists()
    except _DATA_ERRORS:
        report.row("学习进度", "无法读取 state.json，请保留原文件并从备份恢复。", False)
    else:
        report.row(
            "学习进度",
            "state.json 读取正常" if recorded else "尚无进度，首次学习时自动保存。",
        )


def run_doctor(
    workspace: Path | None, *, show_commands: bool = True
) -> tuple[Text, bool]:
    """收集诊断信息。未创建工作区或未连接交互终端都不影响检查结果。"""
    report = _Report()
    encoding = (getattr(sys.stdout, "encoding", None) or "未知编码").upper()
    _environment(report, encoding)
    _course(report)
    _judge(report)
    if workspace is None:
        report.row("学习目录", "尚未初始化，首次启动可自动创建。", None)
    else:
        _workspace(report, workspace, show_commands=show_commands)
    if report.ok:
        report.text.append("\n\n 环境就绪", "bold green")
        if show_commands:
            report.text.append("  ·  qiaoma start", "bold green")
    elif show_commands:
        report.text.append(
            "\n\n 请处理 × 标记的项目，再运行 qiaoma doctor。", "bold red"
        )
    if encoding not in {"UTF-8", "UTF8", "未知编码"}:
        # 旧式 Windows 重定向流常为 GBK，可显示中文但不支持勾号。
        report.text.plain = report.text.plain.replace("✓", "+").replace("×", "x")
        try:
            report.text.plain.encode(encoding)
        except (UnicodeError, LookupError):
            if not show_commands:
                return Text(
                    "Checks passed." if report.ok else "Checks failed."
                ), report.ok
            result = (
                "Checks passed. Run qiaoma start." if report.ok else "Checks failed."
            )
            report.text = Text(
                f"Qiaoma {__version__} - {result}\n"
                "Set PYTHONIOENCODING=utf-8 and rerun qiaoma doctor for details."
            )
    return report.text, report.ok
