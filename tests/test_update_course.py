"""升级的前置检查、可恢复性和既有学习记录。"""

from hashlib import sha256
from pathlib import Path

import pytest

from qiaoma.cli import main
from qiaoma.core import upgrade
from qiaoma.core.manifest import load_manifest
from qiaoma.core.workspace import packaged_curriculum


@pytest.fixture
def old(tmp_path, monkeypatch):
    root = tmp_path / "student"
    root.mkdir()
    # 取不含实战轨道的子清单来模拟旧版，测试无需检出历史提交。
    # Windows 检出的清单可能是 CRLF，统一后再构造旧版，避免生成 CRCRLF。
    metadata = (
        (packaged_curriculum() / "info.toml").read_bytes().replace(b"\r\n", b"\n")
    )
    core = metadata.split(b'[[topics]]\nid = "practice"')[0]
    monkeypatch.setattr(upgrade, "_OLD_MANIFEST", sha256(core).hexdigest())
    (root / "info.toml").write_bytes(core.replace(b"\n", b"\r\n"))
    (root / "state.json").write_bytes(
        b'{"current":"variables01","favorites":["variables01"]}'
    )
    (root / "exercises/functions").mkdir(parents=True)
    (root / "exercises/functions/functions05.py").write_bytes(b"# my answer")
    (root / "checks/interview_design").mkdir(parents=True)
    (root / "checks/interview_design/interview_design06.py").write_bytes(
        b"# custom check"
    )
    (root / "checks/interview_design/interview_design07.py").write_text(
        "bf = BloomFilter()\n"
        'bf.add("https://a.cn")\n'
        'assert bf.might_contain("https://a.cn") is True\n'
        'assert bf.might_contain("https://b.cn") is False, "没加过的应判断不存在（简版无冲突时）"\n',
        encoding="utf-8",
    )
    return root


def snapshot(root):
    files = {
        p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()
    }
    assert files.pop(Path(".qiaoma.lock"), b"") == b""
    return files


@pytest.mark.parametrize("action", ["update_course", "update_checks"])
def test_upgrade_waits_for_other_workspace_writers(old, action):
    from concurrent.futures import ThreadPoolExecutor, TimeoutError
    from threading import Event

    from qiaoma.core.locking import workspace_lock

    entered = Event()

    def upgrade_in_another_window():
        entered.set()
        return getattr(upgrade, action)(old)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with workspace_lock(old):
            future = pool.submit(upgrade_in_another_window)
            assert entered.wait(10)
            with pytest.raises(TimeoutError):
                future.result(timeout=0.4)
        future.result(timeout=15)


def test_update_adds_new_topics_but_keeps_edits(old, capsys):
    before = snapshot(old)
    assert len(load_manifest(old).exercises) == 280
    main(["-w", str(old), "update-course"])
    assert "新增 13" in capsys.readouterr().out
    assert len(load_manifest(old).exercises) == 293
    after = snapshot(old)
    changed = {str(path.as_posix()) for path in before if before[path] != after[path]}
    assert changed == {"info.toml", "checks/interview_design/interview_design07.py"}
    assert len(after) - len(before) == 26
    assert not (old / "solutions").exists()
    assert upgrade.update_course(old) == (0, 0)
    assert snapshot(old) == after


@pytest.mark.parametrize("relative", ["info.toml", "checks/organizer/organizer01.py"])
def test_conflicts_abort_before_writing(old, relative):
    conflict = old / relative
    conflict.parent.mkdir(parents=True, exist_ok=True)
    conflict.write_bytes(b"# my course")
    before = snapshot(old)
    with pytest.raises(SystemExit) as exc:
        main(["-w", str(old), "update-course"])
    assert exc.value.code == 1
    assert before == snapshot(old)


def test_does_not_follow_links_for_new_files(old, tmp_path):
    try:
        (old / "exercises/practice").symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pytest.skip("此平台不支持软链接")
    with pytest.raises(ValueError, match="符号链接"):
        upgrade.update_course(old)
    assert not (tmp_path / "practice01.py").exists()


def test_upgrade_does_not_follow_directory_junctions(old, tmp_path, directory_link):
    outside = tmp_path / "outside"
    outside.mkdir()
    directory_link(old / "exercises/practice", outside)
    with pytest.raises(ValueError, match="链接"):
        upgrade.update_course(old)
    assert not list(outside.iterdir())
    assert len(load_manifest(old).exercises) == 280


def test_added_lesson_cannot_replace_a_concurrently_saved_file(old, monkeypatch):
    create = upgrade.create_new_file
    saved = []

    def editor_saved(target, content):
        target.write_bytes(b"# my project")
        saved.append(target)
        create(target, content)

    monkeypatch.setattr(upgrade, "create_new_file", editor_saved)
    with pytest.raises(FileExistsError):
        upgrade.update_course(old)
    assert len(saved) == 1 and saved[0].read_bytes() == b"# my project"
    assert len(load_manifest(old).exercises) == 280


def test_can_resume_after_interruption(old, monkeypatch):
    original = upgrade.create_new_file

    def fail_on_second_file(target, content):
        if Path(target).parts[-3:] == ("checks", "practice", "practice01.py"):
            raise OSError("写入失败")
        return original(target, content)

    with monkeypatch.context() as patch:
        patch.setattr(upgrade, "create_new_file", fail_on_second_file)
        with pytest.raises(OSError):
            upgrade.update_course(old)
    assert len(load_manifest(old).exercises) == 280
    assert upgrade.update_course(old) == (13, 1)
    assert len(load_manifest(old).exercises) == 293


def test_v08_standard_manifest_with_edits(old, capsys, tmp_path):
    (old / "info.toml").write_bytes((packaged_curriculum() / "info.toml").read_bytes())
    folder = old / "checks/variables"
    folder.mkdir()
    path = folder / "variables01.py"
    path.write_bytes(
        (
            'assert isinstance(balance, (int, float)), "balance 应该是一个数字"\r\n'
            'assert abs(balance - 37.5) < 1e-9, f"余额应该是 50 - 12.5 = 37.5，而不是 {balance}"\r\n'
        ).encode()
    )
    (folder / "variables02.py").write_bytes(b"# instructor custom check")
    before = snapshot(old)
    main(["-w", str(old), "update-course"])
    assert "更新 1" in capsys.readouterr().out
    assert (
        path.read_bytes()
        == (packaged_curriculum() / "checks/variables/variables01.py").read_bytes()
    )
    after = snapshot(old)
    assert [key for key in before if before[key] != after[key]] == [
        path.relative_to(old)
    ]
    assert upgrade.update_course(old) == (0, 0)
    assert snapshot(old) == after
