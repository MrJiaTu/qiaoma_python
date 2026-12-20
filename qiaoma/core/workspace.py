"""工作区：初始化学习目录、定位当前工作区、访问打包课程。"""

from __future__ import annotations

import shutil
from pathlib import Path

from .commands import command

DEFAULT_HOME_NAME = ".qiaoma"


def packaged_curriculum() -> Path:
    """随包发布的课程目录（info.toml + exercises/ + checks/）。"""
    return Path(__file__).resolve().parent.parent / "curriculum"


def init_workspace(path: Path) -> Path:
    """把打包课程复制到学习工作区。

    已存在的文件一律不覆盖：重复执行 init 不会丢失学员的
    做题进度（state.json）或已编辑的题目文件，只会补齐新题。
    """
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    source = packaged_curriculum()

    def copy_preserving(src: Path, dst: Path) -> None:
        if src.name == "__pycache__":
            return
        if src.is_dir():
            dst.mkdir(exist_ok=True)
            for child in src.iterdir():
                copy_preserving(child, dst / child.name)
        elif not dst.exists():
            shutil.copyfile(src, dst)

    copy_preserving(source / "info.toml", path / "info.toml")
    for folder in ("exercises", "checks"):
        copy_preserving(source / folder, path / folder)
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
    for candidate in [current, *current.parents]:
        if _is_workspace(candidate):
            return candidate
    if not use_home:
        return None
    home = Path(fallback_home) if fallback_home else Path.home() / DEFAULT_HOME_NAME
    if _is_workspace(home):
        return home
    return None


def start_workspace(path: Path | None = None) -> Path:
    """优先使用当前工作区。首次启动仅在新目录或空目录初始化。"""
    if path is None:
        found = find_workspace()
        if found is not None:
            return found
        path = Path.home() / DEFAULT_HOME_NAME
    target = path.expanduser().resolve()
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
    path = Path(explicit).expanduser().resolve()
    if not path.is_dir():
        return None
    root = find_workspace(path, use_home=False)
    if root is None or path == root:
        return root
    if path.relative_to(root).parts[0] in ("exercises", "checks"):
        return root
    return None
