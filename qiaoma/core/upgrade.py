"""按旧版内容指纹更新工作区中的原版判题文件。"""

from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from .workspace import packaged_curriculum

# v0.6.0 对应文件的 SHA-256，只统一 CRLF 与 LF，不忽略其他改动。
_ORIGINALS = {
    "strings/strings10.py": "50eda06d6272d8341d7509ac47d92e98b799a8604827fdc8939e31a28d1c51b4",
    "closures/closures08.py": "aa1e5cbfed5f4a2b8e2c969b0a8454080007f12e164c4c857b2f00260b26f897",
    "dataclass/dataclass08.py": "2a07a1c2c902caa10c34ed87b5c472850d7b895e2167d9be284f6a860c58f314",
    "concurrency/concurrency09.py": "7982bc527d27c7f6438d159216427006869d41d08fc8bad09d5c87f1a6cd072b",
    "algo_dp/algo_dp05.py": "89cc590d651457797546988983faaddacbd64362067c7571476d5ba2136844b1",
}


# v0.2.0 到 v0.7.0 共用课程清单。仅替换原封未动的旧题面和判题。
_OLD_MANIFEST = "cd9e282e3ee23732c22ad4564a119bce5d7ad875c23bfbbba008f4f46fc445d6"
_COURSE_FILES = {
    "exercises/algo_sort/algo_sort05.py": "6e1ab34f5dc3c97f817f3c3010d4c9aadec543ee8fc1d83e211d9724415bc7f7",
    "exercises/concurrency/concurrency07.py": "350ae281d5a328c6de52d3bfd980b87e2d8161fb774d3f5c73ea14da80be24d7",
    "exercises/functions/functions05.py": "8e62b464362194e90422c4e754d86594ac334ab7584270b5bf1cc75e402b0f84",
    "exercises/interview_basics/interview_basics05.py": "5b8fd02a057ec40cbdd344aafc5e81adb5f30c962aab2a777341fba32a99c389",
    "exercises/interview_design/interview_design06.py": "7dec1121ccdec0a996aa5b24a7aa726498e19293a507cf61403a3f8411ef7884",
    "exercises/interview_design/interview_design07.py": "4d1a6241c50d18f817a461b9edf8acfb3827aa9c359035ef0648cdd7d72f2bb7",
    "checks/algo_tree/algo_tree09.py": "9088362c1d0b9096aa4ece2903464ee8321c2da38131386f0318d89fb94efbe7",
    "checks/interview_design/interview_design06.py": "8156bebdaa6ed04f37548fe2d6d779ae5fdbb134e8b9384b5335da646bf3dca4",
    "checks/interview_design/interview_design07.py": "ccf6f411594063c12e7fb09b7e01f3e2a444ae1c62580911dbc5ddc2dde2e64e",
}


def _normalized(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def _replace(path: Path, data: bytes) -> None:
    temp_path = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            temp.write(data)
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def _refresh_originals(root: Path, originals: dict[str, str]) -> int:
    updated = 0
    for relative, digest in originals.items():
        target = root / relative
        if not target.is_file() or target.resolve() != target:
            continue
        old = _normalized(target.read_bytes())
        if sha256(old).hexdigest() == digest:
            new = (packaged_curriculum() / relative).read_bytes()
            if _normalized(new) != old:
                _replace(target, new)
                updated += 1
    return updated


def update_checks(workspace: Path) -> tuple[int, int]:
    """保留 v0.7.0 升级命令，仅处理最初的五道题。"""
    updated = _refresh_originals(
        workspace.resolve(),
        {"checks/" + path: digest for path, digest in _ORIGINALS.items()},
    )
    return updated, len(_ORIGINALS) - updated


def update_course(workspace: Path) -> tuple[int, int]:
    """升级标准课程。先核对冲突，最后切换清单，中断后可重新执行。"""
    from .manifest import load_manifest

    root = workspace.resolve()
    source = packaged_curriculum()
    info = root / "info.toml"
    if info.resolve() != info:
        raise ValueError("课程清单是符号链接，未更新。")
    current = _normalized(info.read_bytes())
    latest = (source / "info.toml").read_bytes()
    if current == _normalized(latest):
        return 0, 0
    if sha256(current).hexdigest() != _OLD_MANIFEST:
        raise ValueError(
            "检测到自定义课程清单，已保留整个工作区。请用 qiaoma init 在新目录体验新版。"
        )

    previous = {ex.id for ex in load_manifest(root).exercises}
    extra = [ex for ex in load_manifest(source).exercises if ex.id not in previous]
    additions = []
    for exercise in extra:
        for path in (exercise.path(source), exercise.check_path(source)):
            target = root / path.relative_to(source)
            if target.resolve() != target:
                raise ValueError(f"新增题目路径中含符号链接，未更新。{target}")
            if target.exists():
                if not target.is_file() or _normalized(
                    target.read_bytes()
                ) != _normalized(path.read_bytes()):
                    raise ValueError(f"新增题目与已有文件冲突，未更新。{target}")
            else:
                additions.append((target, path.read_bytes()))

    for target, content in additions:
        target.parent.mkdir(parents=True, exist_ok=True)
        _replace(target, content)
    updated, _ = update_checks(root)
    updated += _refresh_originals(root, _COURSE_FILES)
    _replace(info, latest)
    return len(extra), updated
