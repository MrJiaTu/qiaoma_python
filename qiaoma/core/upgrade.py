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


def update_checks(workspace: Path) -> tuple[int, int]:
    """返回更新和跳过的文件数。只检查固定路径，不依赖工作区清单。"""
    checks = workspace.resolve() / "checks"
    updated = 0
    for relative, digest in _ORIGINALS.items():
        target = checks / relative
        if not target.is_file() or target.resolve() != target:
            continue
        old = target.read_bytes().replace(b"\r\n", b"\n")
        if sha256(old).hexdigest() != digest:
            continue
        new = (packaged_curriculum() / "checks" / relative).read_bytes()
        if new.replace(b"\r\n", b"\n") == old:
            continue

        temp_path = None
        try:
            with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
                temp_path = Path(temp.name)
                temp.write(new)
            temp_path.replace(target)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
        updated += 1
    return updated, len(_ORIGINALS) - updated
