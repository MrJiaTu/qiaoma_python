"""reset / workspace 模块测试：题目重置与课程初始化。"""

from __future__ import annotations

from pathlib import Path

import pytest

from qiaoma.core.manifest import load_manifest
from qiaoma.core.reset import reset_exercise
from qiaoma.core.workspace import find_workspace, init_workspace, packaged_curriculum


def test_packaged_curriculum_exists():
    root = packaged_curriculum()
    assert (root / "info.toml").is_file()
    assert (root / "exercises").is_dir()
    assert (root / "checks").is_dir()


def test_init_workspace_copies_curriculum(tmp_path: Path):
    target = tmp_path / "learn"
    init_workspace(target)
    assert (target / "info.toml").is_file()
    manifest = load_manifest(target)
    for ex in manifest.exercises:
        assert ex.path(target).is_file(), f"缺少题目文件 {ex.id}"
        assert ex.check_path(target).is_file(), f"缺少检查文件 {ex.id}"


def test_init_workspace_keeps_existing_state(tmp_path: Path):
    target = tmp_path / "learn"
    init_workspace(target)
    (target / "state.json").write_text('{"completed": ["a"]}', encoding="utf-8")
    init_workspace(target)
    assert '"completed"' in (target / "state.json").read_text(encoding="utf-8")


def test_reset_restores_original_code(tmp_path: Path):
    target = tmp_path / "learn"
    init_workspace(target)
    manifest = load_manifest(target)
    first = manifest.exercises[0]
    original = first.path(target).read_text(encoding="utf-8")

    first.path(target).write_text("# 被我改坏了\n", encoding="utf-8")
    reset_exercise(target, first)
    assert first.path(target).read_text(encoding="utf-8") == original


def test_find_workspace_detects_current_dir(tmp_path: Path):
    target = tmp_path / "learn"
    init_workspace(target)
    assert find_workspace(target) == target
    assert find_workspace(target / "exercises") == target


def test_find_workspace_returns_none_for_plain_dir(tmp_path: Path):
    assert find_workspace(tmp_path, fallback_home=tmp_path / "no-home") is None


def test_reset_keeps_original_bytes_and_fails_closed_when_drafts_are_unavailable(
    workspace,
):
    exercise = load_manifest(workspace).exercises[0]
    path = exercise.path(workspace)
    before = b"\xef\xbb\xbfvalue = 4\r\n"
    path.write_bytes(before)
    reset_exercise(workspace, exercise)
    (saved,) = (workspace / "drafts").glob("variables01-*.py")
    assert saved.read_bytes() == before
    (workspace / "drafts").rename(workspace / "old-drafts")
    (workspace / "drafts").write_bytes(b"occupied")
    path.write_bytes(before)
    with pytest.raises(OSError):
        reset_exercise(workspace, exercise)
    assert path.read_bytes() == before


def test_reinit_only_copies_missing_files_and_preserves_concurrent_creation(
    tmp_path, monkeypatch
):
    from qiaoma.core import workspace

    root = init_workspace(tmp_path / "course")
    path = root / "exercises/variables/variables01.py"
    path.rename(root / "saved")
    copy = workspace._copy_new
    calls = []

    def also_saved_by_editor(source, dest):
        calls.append(dest)
        dest.write_bytes(b"# just saved")
        copy(source, dest)

    monkeypatch.setattr(workspace, "_copy_new", also_saved_by_editor)
    init_workspace(root)
    assert calls == [path]
    assert path.read_bytes() == b"# just saved"


def test_reset_can_create_missing_file_but_never_replace_a_new_one(workspace):
    from qiaoma.core.reset import AnswerChanged, replace_answer

    exercise = load_manifest(workspace).exercises[0]
    path = exercise.path(workspace)
    path.rename(workspace / "saved")
    reset_exercise(workspace, exercise, expected=None)
    source = exercise.path(packaged_curriculum()).read_bytes()
    assert path.read_bytes() == source
    with pytest.raises(AnswerChanged):
        replace_answer(workspace, exercise, b"# late reset", expected=None)
    assert path.read_bytes() == source


def test_directory_link_never_writes_or_backs_up_external_answers(
    workspace, tmp_path, directory_link
):
    from qiaoma.core.backup import backup_workspace
    from qiaoma.core.reset import save_draft

    exercise = load_manifest(workspace).exercises[0]
    folder = exercise.path(workspace).parent
    outside = folder.rename(tmp_path / "outside")
    original = {p: p.read_bytes() for p in outside.iterdir()}
    directory_link(folder, outside)
    directory_link(workspace / "drafts", outside)
    with pytest.raises(ValueError, match="链接"):
        init_workspace(workspace)
    with pytest.raises(PermissionError, match="链接"):
        reset_exercise(workspace, exercise)
    with pytest.raises(PermissionError, match="链接"):
        save_draft(workspace, exercise, "# do not write")
    archive = tmp_path / "备份.zip"
    with pytest.raises(ValueError, match="链接"):
        backup_workspace(workspace, archive)
    assert not archive.exists()
    assert {p: p.read_bytes() for p in outside.iterdir()} == original
