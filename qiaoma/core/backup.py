"""离线备份学习工作区，恢复时只写入新目录，绝不执行包内代码。"""

from __future__ import annotations

import json
import os
import stat
import zlib
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile

from .locking import workspace_lock
from .manifest import parse_manifest
from .state import PREVIOUS_STATE, State, StateReadError, unique_fields, write_snapshot
from .workspace import check_student_path, find_workspace, portable_name

_INDEX = "qiaoma-backup.json"
_FORMAT = "qiaoma-workspace-v1"
_MAX_FILES = 10000
_MAX_FILE = 16 * 1024 * 1024
_MAX_TOTAL = 128 * 1024 * 1024
_FOLDERS = ("exercises", "checks", "drafts")
_META = ("info.toml", "state.json", PREVIOUS_STATE)


@dataclass(frozen=True)
class BackupInfo:
    """已校验的清单摘要，不包含学员代码、题名或个人路径。"""

    files: int
    exercises: int
    completed: int
    drafts: int
    has_progress: bool
    has_previous: bool
    fingerprint: str


def _check_name(name: str) -> None:
    parts = name.split("/")
    if not all(portable_name(part) for part in parts) or (
        name not in _META
        and not (
            len(parts) >= 2 and parts[0] in _FOLDERS and name.lower().endswith(".py")
        )
    ):
        raise ValueError("备份中含有不支持的路径或文件名。")


def _check_size(count: int, size: int, total: int) -> None:
    if count > _MAX_FILES or size > _MAX_FILE or total > _MAX_TOTAL:
        raise ValueError("备份文件过多或过大，请改为手动复制整个学习目录。")


def _check_parents(names: set[str]) -> None:
    """预览时也拒绝文件兼作父目录的备份，包含只在大小写上有区别的名称。"""
    for name in names:
        if any(name[:i] in names for i, char in enumerate(name) if char == "/"):
            raise ValueError("备份中的文件名和目录名冲突，无法恢复。")


def _summary(names: set[str], meta: dict[str, bytes], index: bytes) -> BackupInfo:
    """只校验实际收录的内容。生成、预览和恢复使用同一套规则。"""
    if "info.toml" not in meta:
        raise ValueError("备份缺少课程清单 info.toml。")
    course = parse_manifest(meta["info.toml"])
    base = Path(".")
    for ex in course.exercises:
        if not {ex.path(base).as_posix(), ex.check_path(base).as_posix()} <= names:
            raise ValueError(f"缺少 {ex.id} 的题面或检查文件，请先运行 doctor。")
    if PREVIOUS_STATE in meta:
        State.from_bytes(base, meta[PREVIOUS_STATE])
        if "state.json" not in meta:
            raise StateReadError("缺少 state.json，已保留本地进度备份。")
    completed = 0
    if "state.json" in meta:
        state = State.from_bytes(base, meta["state.json"])
        completed = sum(state.is_done(ex.id) for ex in course.exercises)
    return BackupInfo(
        len(names),
        len(course.exercises),
        completed,
        sum(name.startswith("drafts/") for name in names),
        "state.json" in meta,
        PREVIOUS_STATE in meta,
        sha256(index).hexdigest(),
    )


def _files(root: Path):
    """只收集敲码维护的文件，跳过缓存，不跟随链接或 Windows 目录联接。"""
    for name in _META:
        path = root / name
        if path.is_symlink() or path.resolve() != path:
            raise ValueError("学习目录中的记录或清单是链接，已取消备份。")
        if path.exists():
            yield path
    pending = [root / name for name in _FOLDERS]
    while pending:
        folder = pending.pop()
        if folder.is_symlink() or folder.resolve() != folder:
            raise ValueError("学习目录中含链接，已取消备份。")
        if not folder.exists():
            continue
        for path in sorted(folder.iterdir()):
            if path.name == "__pycache__":
                continue
            if path.is_symlink() or path.resolve() != path:
                raise ValueError("学习目录中含链接，已取消备份。")
            if path.is_dir():
                pending.append(path)
            elif path.suffix.lower() == ".py":
                yield path


def backup_workspace(workspace: Path, output: Path) -> int:
    """独占创建 ZIP。失败时只清理本次新建的文件。"""
    root = workspace.resolve()
    check_student_path(root)
    check_student_path(output)
    if output.suffix.lower() != ".zip" or output.resolve().is_relative_to(root):
        raise ValueError("请把 .zip 备份保存在学习目录之外。")
    digests = {}
    meta = {}
    seen = set()
    total = 0
    try:
        handle = output.open("xb")
    except FileExistsError as error:
        raise ValueError("备份文件已存在，请换一个新文件名。") from error
    try:
        with (
            handle,
            workspace_lock(root),
            ZipFile(handle, "w", ZIP_DEFLATED) as archive,
        ):
            for path in _files(root):
                name = path.relative_to(root).as_posix()
                _check_name(name)
                if name.casefold() in seen or not path.is_file():
                    raise ValueError("存在同名文件或非常规文件，已取消备份。")
                seen.add(name.casefold())
                size = path.stat().st_size
                total += size
                _check_size(len(seen), size, total)
                data = path.read_bytes()
                if len(data) != size:
                    raise ValueError("文件正在被外部编辑器修改，请保存后重试。")
                archive.writestr(name, data)
                digests[name] = sha256(data).hexdigest()
                if name in _META:
                    meta[name] = data
            _check_parents(seen)
            index = json.dumps({"format": _FORMAT, "files": digests}).encode("utf-8")
            _check_size(len(seen) + 1, len(index), total + len(index))
            _summary(set(digests), meta, index)
            # 外部编辑器不参与工作区锁。同样长度的修改、增删草稿都要识别。
            pending = digests.copy()
            for path in _files(root):
                name = path.relative_to(root).as_posix()
                if (
                    name not in pending
                    or not path.is_file()
                    or path.stat().st_size > _MAX_FILE
                    or sha256(path.read_bytes()).hexdigest() != pending.pop(name)
                ):
                    raise ValueError("备份期间学习文件发生变化，请保存后重试。")
            if pending:
                raise ValueError("备份期间学习文件发生变化，请保存后重试。")
            archive.writestr(_INDEX, index)
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return len(digests)


def _unpack(archive: ZipFile, root: Path | None) -> BackupInfo:
    members = archive.infolist()
    seen = set()
    total = 0
    for member in members:
        name = member.filename
        if name != _INDEX:
            _check_name(name)
        if (
            name != member.orig_filename
            or name.casefold() in seen
            or stat.S_IFMT(member.external_attr >> 16) not in (0, stat.S_IFREG)
            or member.flag_bits & 1
            or member.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
        ):
            raise ValueError("备份含有重复、加密或非常规文件。")
        seen.add(name.casefold())
        total += member.file_size
        _check_size(len(seen), member.file_size, total)

    _check_parents(seen)
    names = set(archive.namelist())
    if not {_INDEX, "info.toml"} <= names:
        raise ValueError("缺少备份清单，请选择敲码生成的备份 ZIP。")
    raw = archive.read(_INDEX)
    index = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    if (
        not isinstance(index, dict)
        or index.get("format") != _FORMAT
        or not isinstance(index.get("files"), dict)
        or set(index["files"]) != names - {_INDEX}
    ):
        raise ValueError("备份清单与文件不匹配，已取消恢复。")
    meta = {}
    for name, digest in index["files"].items():
        data = archive.read(name)
        if sha256(data).hexdigest() != digest:
            raise ValueError("备份校验失败，文件已变更。")
        if name in _META:
            meta[name] = data
        if root is not None:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as handle:
                handle.write(data)
    return _summary(set(index["files"]), meta, raw)


def _read_backup(source: Path, root: Path | None = None) -> BackupInfo:
    try:
        with ZipFile(source) as archive:
            return _unpack(archive, root)
    except (
        BadZipFile,
        EOFError,
        zlib.error,
        UnicodeError,
        json.JSONDecodeError,
        RecursionError,
        NotImplementedError,
    ) as error:
        raise ValueError("备份 ZIP 损坏或格式无效，已取消操作。") from error


def inspect_backup(source: Path) -> BackupInfo:
    """只读核验 ZIP 内的每个文件，不解压到磁盘，不运行任何代码。"""
    return _read_backup(source)


def restore_workspace(
    source: Path, destination: Path, *, expected: BackupInfo | None = None
) -> int:
    """先在同级临时目录校验全部内容，最后将完整工作区改名到新位置。"""
    check_student_path(destination)
    if destination.exists() or destination.is_symlink():
        raise ValueError("恢复目录已存在，请指定尚未创建的新目录。")
    # 父工作区会递归收集这三个目录中的代码，避免下一次备份混入另一套答案。
    target = destination.resolve()
    outer = find_workspace(target.parent, use_home=False)
    if outer is not None and any(
        target.is_relative_to(outer / name) for name in _FOLDERS
    ):
        raise ValueError("请在已有学习目录的题面、检查和草稿文件夹之外恢复。")
    with TemporaryDirectory(dir=destination.parent, prefix=".qiaoma-restore-") as temp:
        root = Path(temp) / "workspace"
        root.mkdir()
        info = _read_backup(source, root)
        if expected is not None and info != expected:
            raise ValueError("备份在预览后已更改，请重新选择并核对。")
        if destination.exists() or destination.is_symlink():
            raise ValueError("恢复目录已存在，未覆盖任何文件。")
        root.rename(destination)
        return info.files


def recover_progress(workspace: Path, *, confirm: bool) -> tuple[int, Path | None]:
    """预览或从上一次有效记录恢复损坏/丢失的 state.json，保留坏文件原件。"""
    with workspace_lock(workspace):
        path, previous = workspace / "state.json", workspace / PREVIOUS_STATE
        if path.is_symlink() or previous.is_symlink() or not previous.is_file():
            raise ValueError("未找到可用的本地进度备份，请从工作区 ZIP 恢复到新目录。")
        data = previous.read_bytes()
        try:
            prior = State.from_bytes(workspace, data)
        except StateReadError as error:
            raise ValueError("上次的进度备份也已损坏，请从工作区 ZIP 恢复。") from error
        original = path.read_bytes() if path.exists() else None
        if original is not None:
            try:
                State.from_bytes(workspace, original)
            except StateReadError:
                pass
            else:
                raise ValueError("当前 state.json 可以正常读取，已取消恢复。")
        preserved = None
        if confirm:
            if original is not None:
                with NamedTemporaryFile(
                    dir=workspace, prefix="state-damaged-", suffix=".json", delete=False
                ) as copy:
                    copy.write(original)
                    copy.flush()
                    os.fsync(copy.fileno())
                    preserved = Path(copy.name)
            write_snapshot(path, data, expected=original)
        return len(prior.completed), preserved
