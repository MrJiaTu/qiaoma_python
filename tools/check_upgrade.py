"""从本地 Git 标签重建课程副本，验证离线升级、用户改动保护和幂等性。"""

from __future__ import annotations

import argparse
import subprocess
from codecs import BOM_UTF8
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from qiaoma.core.upgrade import update_course
from qiaoma.core.workspace import packaged_curriculum

REPO = Path(__file__).resolve().parents[1]
PREFIX = "qiaoma/curriculum/"
TAGS = (
    "v0.2.0",
    "v0.6.0",
    "v0.7.0",
    "v0.8.0",
    "v0.9.0",
    "v1.0.0",
    "v1.0.1",
    "v1.0.2",
    "v1.1.0",
)
DEV0_SHA256 = "8f7879c582a0e10671b02b88296608d5f5a6284ec7c706d5907972a0249d2a67"
DEV1_COMMIT = "f1a9e630f8d334b4d3ce1028f4e94d93b7bce9a6"


def history(tag: str) -> dict[str, bytes]:
    data = subprocess.check_output(
        [
            "git",
            "archive",
            "--format=zip",
            tag,
            *(PREFIX + p for p in ("info.toml", "checks", "exercises")),
        ],
        cwd=REPO,
    )
    with ZipFile(BytesIO(data)) as archive:
        return {
            item.filename.removeprefix(PREFIX): archive.read(item).replace(
                b"\r\n", b"\n"
            )
            for item in archive.infolist()
            if not item.is_dir() and item.filename.startswith(PREFIX)
        }


def latest() -> dict[str, bytes]:
    root = packaged_curriculum()
    files = [root / "info.toml"]
    for area in ("checks", "exercises"):
        files.extend((root / area).rglob("*.py"))
    return {
        p.relative_to(root).as_posix(): p.read_bytes().replace(b"\r\n", b"\n")
        for p in files
    }


def preview(wheel: Path, current: dict[str, bytes]) -> dict[str, bytes]:
    """不安装旧包，只从已核对的本地预览包读取课程原件。"""
    data = wheel.read_bytes()
    if sha256(data).hexdigest() != DEV0_SHA256:
        raise SystemExit("文件与已留存的 1.1.0.dev0 wheel 摘要不符，请核对原件。")
    with ZipFile(BytesIO(data)) as archive:
        return {
            name: archive.read(PREFIX + name).replace(b"\r\n", b"\n")
            for name in current
        }


def fingerprints(
    current: dict[str, bytes],
    old: dict[str, bytes],
    stable: dict[str, bytes] | None = None,
    version: str = "1.1.0.dev0",
) -> str:
    header = (
        '"""0.8.0 至 1.0.2 的清单和本次涉及的 1.0.2 原件指纹（统一为 LF）。"""'
        if stable is None
        else f'"""{version} 预览版清单和不同于 1.0.2 的原件指纹（统一为 LF）。"""'
    )
    lines = [
        header,
        "",
        f'COURSE_DIGEST = "{sha256(old["info.toml"]).hexdigest()}"',
        "ORIGINALS = {",
    ]
    for name, content in sorted(old.items()):
        if stable is not None and content == stable.get(name):
            continue
        if name != "info.toml" and current[name] != content:
            lines.append(f'    "{name}": "{sha256(content).hexdigest()}",')
    return "\n".join([*lines, "}", ""])


def verify(tag: str, current: dict[str, bytes], originals: dict[str, bytes]) -> bool:
    with TemporaryDirectory(prefix="qiaoma-upgrade-") as temp:
        root = Path(temp).resolve() / "旧版 课程"
        for name, content in originals.items():
            dest = root / name
            if not dest.resolve().is_relative_to(root):
                raise ValueError(name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content.replace(b"\n", b"\r\n"))
        keep = {
            "state.json": b'{"completed":["variables02"],"future":42}',
            "exercises/variables/variables02.py": "# 我的答案\r\n".encode(),
            "checks/variables/variables02.py": b"# custom check\n",
            "exercises/variables/variables03.py": BOM_UTF8
            + originals["exercises/variables/variables03.py"],
        }
        for name, content in keep.items():
            (root / name).write_bytes(content)
        added, updated = update_course(root)
        errors = [
            name for name, data in keep.items() if (root / name).read_bytes() != data
        ]
        for name, data in current.items():
            if (
                name not in keep
                and (root / name).read_bytes().replace(b"\r\n", b"\n") != data
            ):
                errors.append(name)
        if update_course(root) != (0, 0):
            errors.append("重复升级仍有改动")
        # 用会被替换的原件再模拟学员编辑，不能只检查本来就不涉及升级的文件。
        modified = {
            name: content + b"\n# local edit\r\n"
            for name, content in originals.items()
            if name != "info.toml" and current.get(name) != content
        }
        for name, data in modified.items():
            (root / name).write_bytes(data)
        if update_course(root) != (0, 0):
            errors.append("修改过的原件被更新")
        errors.extend(
            name
            for name, data in modified.items()
            if (root / name).read_bytes() != data
        )
        print(
            tag,
            f"新增 {added} 题，更新 {updated} 份，额外复核 {len(modified)} 份修改，异常 {len(errors)}",
            *errors[:10],
        )
        return not errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write-fingerprints",
        action="store_true",
        help="重新生成原件指纹，另行运行验证",
    )
    parser.add_argument("--dev0-wheel", type=Path, help="可选的 1.1.0.dev0 原始 wheel")
    args = parser.parse_args()
    current = latest()
    stable = history("v1.0.2")
    dev1 = history(DEV1_COMMIT)
    outputs = {
        "originals_v1.py": fingerprints(current, stable),
        "originals_dev1.py": fingerprints(current, dev1, stable, "1.1.0.dev1"),
    }
    if args.dev0_wheel:
        previous = preview(args.dev0_wheel, current)
        outputs["originals_dev0.py"] = fingerprints(current, previous, stable)
    for filename, expected in outputs.items():
        output = REPO / "qiaoma/core" / filename
        if args.write_fingerprints:
            output.write_text(expected, encoding="utf-8", newline="\n")
            print("已写入", output, "共", expected.count('.py"'), "份原件")
        elif output.read_text(encoding="utf-8") != expected:
            raise SystemExit(f"{filename} 未同步，请检查后运行 --write-fingerprints。")
    if not args.write_fingerprints:
        results = [verify(tag, current, history(tag)) for tag in TAGS]
        if args.dev0_wheel:
            results.append(verify("1.1.0.dev0", current, previous))
        results.append(verify("1.1.0.dev1", current, dev1))
        raise SystemExit(0 if all(results) else 1)
