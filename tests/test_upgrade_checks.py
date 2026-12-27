"""仅替换 v0.6.0 原版判题文件。"""

from pathlib import Path

import pytest

from qiaoma.cli import main
from qiaoma.core.workspace import init_workspace, packaged_curriculum

ORIGINALS = {
    "strings/strings10.py": 'assert is_lucky is True, "12321 反着读还是 12321，应该是幸运号"\n',
    "closures/closures08.py": (
        'assert ranking == [("大闸蟹", 500), ("月饼", 300), ("茶叶", 200)], '
        'f"按销量降序：{ranking}"\n'
    ),
    "dataclass/dataclass08.py": (
        'assert menu == {"鱼香肉丝": 28.0, "麻婆豆腐": 18.0}\n'
        'src = open("exercises/dataclass/dataclass08.py", encoding="utf-8").read()\n'
        'assert "Dict[str, float]" in src or "dict[str, float]" in src, '
        '"要给 menu 写 Dict[str, float] 类型注解"\n'
    ),
    "concurrency/concurrency09.py": (
        'src = open("exercises/concurrency/concurrency09.py", encoding="utf-8").read()\n'
        'assert "pool.map" in src, "要用线程池的 map 执行"\n'
        'assert results == ["图1", "图2", "图3", "图4", "图5"]\n'
    ),
    "algo_dp/algo_dp05.py": (
        "assert knapsack([(2, 3), (3, 4), (4, 5)], 5) == 7\n"
        "assert knapsack([(1, 1)], 0) == 0\n"
        "assert knapsack([(5, 10)], 4) == 0\n"
    ),
}


@pytest.fixture
def old_workspace(tmp_path: Path) -> Path:
    root = init_workspace(tmp_path / "old")
    for relative, source in ORIGINALS.items():
        (root / "checks" / relative).write_bytes(source.replace("\n", "\r\n").encode())
    return root


def test_update_originals_is_explicit_and_repeatable(old_workspace, capsys):
    root = old_workspace
    (root / "state.json").write_bytes(b'{"completed": ["strings10"]}')
    (root / "exercises/strings/strings10.py").write_bytes(b"# my answer\n")
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    init_workspace(root)
    assert all(p.read_bytes() == data for p, data in before.items())

    main(["-w", str(root), "update-checks"])
    assert "已更新 5" in capsys.readouterr().out
    before[root / ".qiaoma.lock"] = b""
    for relative in ORIGINALS:
        before[root / "checks" / relative] = (
            packaged_curriculum() / "checks" / relative
        ).read_bytes()
    main(["-w", str(root), "update-checks"])
    assert "已更新 0" in capsys.readouterr().out
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_skip_missing_and_customized(old_workspace, monkeypatch, capsys):
    root = old_workspace
    custom = root / "checks/strings/strings10.py"
    custom.write_bytes(custom.read_bytes() + b"# edited\n")
    missing = root / "checks/closures/closures08.py"
    missing.unlink()
    monkeypatch.chdir(root)
    main(["update-checks"])
    assert "跳过 2" in capsys.readouterr().out
    assert custom.read_bytes().endswith(b"# edited\n")
    assert not missing.exists()


def test_invalid_explicit_path_never_updates_home(old_workspace, tmp_path, monkeypatch):
    home_workspace = old_workspace.rename(tmp_path / ".qiaoma")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    target = home_workspace / "checks/strings/strings10.py"
    original = target.read_bytes()
    with pytest.raises(SystemExit) as error:
        main(["-w", str(tmp_path / "missing"), "update-checks"])
    assert error.value.code == 1
    assert target.read_bytes() == original


@pytest.mark.parametrize(
    "relative", ["checks", "checks/strings", "checks/strings/strings10.py"]
)
def test_skip_linked_paths(old_workspace, relative, tmp_path):
    link = old_workspace / relative
    external = link.rename(tmp_path / "outside")
    try:
        link.symlink_to(external, target_is_directory=external.is_dir())
    except OSError:
        pytest.skip("此平台不支持创建软链接")
    target = old_workspace / "checks/strings/strings10.py"
    original = target.read_bytes()
    main(["-w", str(old_workspace), "update-checks"])
    assert link.is_symlink()
    assert target.read_bytes() == original


def test_upgrade_checks_skips_linked_folder(old_workspace, tmp_path, directory_link):
    folder = old_workspace / "checks/strings"
    outside = folder.rename(tmp_path / "outside")
    before = (outside / "strings10.py").read_bytes()
    directory_link(folder, outside)
    main(["-w", str(old_workspace), "update-checks"])
    assert (outside / "strings10.py").read_bytes() == before


def test_write_failure_does_not_truncate_or_leave_temp(old_workspace, monkeypatch):
    checks = old_workspace / "checks"
    original = {p: p.read_bytes() for p in checks.rglob("*") if p.is_file()}

    def fail_replace(self, target):
        raise OSError("无法写入")

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(SystemExit) as error:
        main(["-w", str(old_workspace), "update-checks"])
    assert error.value.code == 1
    assert {p: p.read_bytes() for p in checks.rglob("*") if p.is_file()} == original
