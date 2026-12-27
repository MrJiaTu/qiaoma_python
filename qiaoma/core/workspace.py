"""工作区：初始化学习目录、定位当前工作区、访问打包课程。"""

from __future__ import annotations

import os
import re
from pathlib import Path

from .commands import command

DEFAULT_HOME_NAME = ".qiaoma"


def portable_name(name: str) -> bool:
    """课程编号与备份路径的一段，在 Windows 上也必须是普通文件名。"""
    return (
        isinstance(name, str)
        and bool(name)
        and not name.endswith((" ", "."))
        and not any(c in '<>:"/\\|?*' or ord(c) < 32 for c in name)
        and not re.fullmatch(
            r"CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³]|CONIN\$|CONOUT\$",
            name.split(".", 1)[0].rstrip().upper(),
        )
    )


def packaged_curriculum() -> Path:
    """随包发布的课程目录（info.toml + exercises/ + checks/）。"""
    return Path(__file__).resolve().parent.parent / "curriculum"


def user_path(path: str | Path) -> Path:
    """仅展开主目录，保留末端的链接供后续校验。"""
    try:
        return Path(path).expanduser()
    except RuntimeError as error:
        raise ValueError("找不到用户主目录，请指定完整路径。") from error


def check_student_path(path: Path) -> None:
    """内置课程也有 info.toml，不能把它识别成学员工作区或用作写入目标。"""
    if path.resolve().is_relative_to(packaged_curriculum()):
        raise ValueError("这是敲码的内置课程，请用 start --path 指定其他学习目录。")


def create_new_file(dst: Path, content: bytes) -> None:
    """独占新建。即使检查后恰有另一窗口写入，也不能截断它的内容。"""
    handle = dst.open("xb")
    try:
        with handle:
            handle.write(content)
    except BaseException:
        dst.unlink(missing_ok=True)
        raise


def _copy_new(src: Path, dst: Path) -> None:
    try:
        create_new_file(dst, src.read_bytes())
    except FileExistsError:
        if dst.is_symlink() or not dst.is_file():
            raise ValueError(
                f"学习目录中存在链接或同名目录，未覆盖 {dst.name}"
            ) from None


def _copy_folder(source: Path, destination: Path) -> None:
    """按目录读取一次文件名，重复初始化时只读取缺失的原件。"""
    destination.mkdir(exist_ok=True)
    if destination.resolve() != destination:
        raise ValueError(f"学习目录中含目录链接，已停止初始化 {destination.name}")
    with os.scandir(destination) as entries:
        existing = {item.name: item for item in entries}
    with os.scandir(source) as entries:
        for item in entries:
            if item.name == "__pycache__" or item.is_symlink():
                continue
            target = destination / item.name
            if item.is_dir():
                _copy_folder(Path(item.path), target)
            elif item.name.endswith(".py"):
                found = existing.get(item.name)
                if found is None:
                    _copy_new(Path(item.path), target)
                elif found.is_symlink() or not found.is_file(follow_symlinks=False):
                    raise ValueError(f"已有题目或检查路径并非常规文件 {item.name}")


def init_workspace(path: Path) -> Path:
    """把打包课程复制到学习工作区。

    已存在的文件一律不覆盖：重复执行 init 不会丢失学员的
    做题进度（state.json）或已编辑的题目文件，只会补齐新题。
    """
    path = Path(path).resolve()
    check_student_path(path)
    path.mkdir(parents=True, exist_ok=True)
    source = packaged_curriculum()

    info = path / "info.toml"
    if info.is_symlink() or (info.exists() and not info.is_file()):
        raise ValueError("学习目录中的 info.toml 必须是普通文件。")
    for folder in ("exercises", "checks"):
        _copy_folder(source / folder, path / folder)
    if not info.exists():
        _copy_new(source / "info.toml", info)
    return path


def _is_workspace(path: Path) -> bool:
    return (path / "info.toml").is_file() and (path / "exercises").is_dir()


def find_workspace(
    start: Path | None = None,
    fallback_home: Path | None = None,
    *,
    use_home: bool = True,
) -> Path | None:
    """从 start 向上查找工作区；找不到再看默认主目录 ``~/.qiaoma``。"""
    current = Path(start or Path.cwd()).resolve()
    check_student_path(current)
    for candidate in [current, *current.parents]:
        if _is_workspace(candidate):
            return candidate
    if not use_home:
        return None
    home = Path(fallback_home) if fallback_home else Path.home() / DEFAULT_HOME_NAME
    if _is_workspace(home):
        check_student_path(home)
        return home
    return None


def start_workspace(path: Path | None = None) -> Path:
    """优先使用当前工作区。首次启动仅在新目录或空目录初始化。"""
    if path is None:
        found = find_workspace()
        if found is not None:
            return found
        path = Path.home() / DEFAULT_HOME_NAME
    target = user_path(path).resolve()
    check_student_path(target)
    if _is_workspace(target):
        return target
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise ValueError(
            f"{target} 已有内容且不是有效的学习工作区。"
            f"请使用 {command('start', '--path')} 指定一个新目录。"
        )
    return init_workspace(target)


def selected_workspace(explicit: str | None) -> Path | None:
    """自动发现可向上查找，显式路径只能指向工作区或其课程子目录。"""
    if explicit is None:
        return find_workspace()
    if not explicit:
        raise ValueError("请用 -w 指定非空的学习目录。")
    path = user_path(explicit).resolve()
    if not path.is_dir():
        return None
    root = find_workspace(path, use_home=False)
    if root is None or path == root:
        return root
    if path.relative_to(root).parts[0] in ("exercises", "checks"):
        return root
    return None
