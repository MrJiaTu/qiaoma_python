"""只在临时目录中演练备份、误操作和损坏进度恢复。"""

import json
from codecs import BOM_UTF8
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import pytest

from qiaoma.cli import main
from qiaoma.core import backup
from qiaoma.core.backup import backup_workspace, recover_progress, restore_workspace
from qiaoma.core.doctor import run_doctor
from qiaoma.core.state import PREVIOUS_STATE, State, StateReadError


def _record(workspace):
    path = workspace / "state.json"
    first = (
        BOM_UTF8 + b'{"completed":["variables01","legacy"],"current":"strings01"}\r\n'
    )
    path.write_bytes(first)
    with State.load(workspace).edit() as state:
        state.toggle_favorite("strings01")
        state.record_result("variables02", "failed")
        state.record_help("variables02", 1)
        state.daily_goals["review"] = 7
    assert (workspace / PREVIOUS_STATE).read_bytes() == first
    return path, first


def test_cli_roundtrip_keeps_bytes_without_running_code(workspace, tmp_path, capsys):
    _record(workspace)
    draft = workspace / "drafts" / "冲突 1.py"
    draft.parent.mkdir()
    draft.write_bytes(BOM_UTF8 + "结果 = '好'\r\n".encode())
    script = workspace / "checks/strings/strings01.py"
    marker = tmp_path / "not-executed"
    script.write_text(f"open({str(marker)!r}, 'w')", encoding="utf-8")
    (workspace / "笔记.txt").write_bytes(b"personal")
    (draft.parent / "private.txt").write_bytes(b"personal")
    original = {
        p.relative_to(workspace): p.read_bytes()
        for p in workspace.rglob("*")
        if p.is_file()
    }
    target = tmp_path / "新 学习目录 [测试]"
    archive = tmp_path / "学习 备份.zip"
    main(["-w", str(workspace), "backup", "--output", str(archive)])
    main(["restore", str(archive), "--path", str(target)])
    output = capsys.readouterr().out
    assert "已备份" in output and "已校验并恢复" in output and str(target) in output
    assert not marker.exists()
    restored = {
        p.relative_to(target): p.read_bytes() for p in target.rglob("*") if p.is_file()
    }
    assert restored == {
        p: data
        for p, data in original.items()
        if p.suffix != ".txt" and p.name != ".qiaoma.lock"
    }
    state = State.load(target)
    assert state.completed == {"variables01", "legacy"}
    assert state.favorites == {"strings01"} and state.mistakes == {"variables02"}
    assert state.daily_goals["review"] == 7
    assert state.current_id == "strings01" and state.help_used("variables02")
    for name, data in original.items():
        assert (workspace / name).read_bytes() == data


def test_fresh_workspace_and_no_overwrite(workspace, tmp_path):
    path = tmp_path / "one.zip"
    assert backup_workspace(workspace, path) == 7
    before = path.read_bytes()
    with pytest.raises(ValueError, match="已存在"):
        backup_workspace(workspace, path)
    assert path.read_bytes() == before
    with pytest.raises(ValueError, match="之外"):
        backup_workspace(workspace, workspace / "nested.zip")
    target = tmp_path / "restored"
    assert restore_workspace(path, target) == 7
    assert not (target / "state.json").exists()
    with pytest.raises(ValueError, match="已存在"):
        restore_workspace(path, target)
    with pytest.raises(SystemExit):
        main(
            [
                "-w",
                str(workspace),
                "restore",
                str(path),
                "--path",
                str(tmp_path / "bad"),
            ]
        )
    assert not (tmp_path / "bad").exists()


def test_backup_includes_mixed_case_python_drafts(workspace, tmp_path):
    drafts = workspace / "drafts"
    drafts.mkdir()
    (drafts / "练习.PY").write_bytes(b"# unfinished\r\n")
    (drafts / "笔记.txt").write_bytes(b"private")
    source = tmp_path / "drafts.zip"
    backup_workspace(workspace, source)
    assert backup.inspect_backup(source).drafts == 1
    target = tmp_path / "restored-drafts"
    restore_workspace(source, target)
    assert (target / "drafts/练习.PY").read_bytes() == b"# unfinished\r\n"
    assert not (target / "drafts/笔记.txt").exists()


@pytest.mark.parametrize("folder", ["exercises", "checks", "drafts"])
def test_restore_cannot_put_a_second_course_inside_managed_files(
    workspace, tmp_path, folder
):
    source = tmp_path / "course.zip"
    backup_workspace(workspace, source)
    parent = workspace / folder
    parent.mkdir(exist_ok=True)
    destination = parent / "new"
    with pytest.raises(ValueError, match="学习目录"):
        restore_workspace(source, destination)
    assert not destination.exists()


@pytest.mark.parametrize(
    "name",
    [
        "../escape.py",
        "checks/../../escape.py",
        "exercises/C:/bad.py",
        r"drafts\..\bad.py",
        "/tmp/file.py",
        "drafts/con.py",
        "drafts/name./x.py",
        "drafts/a.py:stream",
        ".git/config",
    ],
)
def test_unsafe_members_leave_destination_absent(tmp_path, name):
    path = tmp_path / "invalid.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr(name, "pass")
    with pytest.raises(ValueError, match="路径"):
        restore_workspace(path, tmp_path / "new")
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize(
    "kind", ["duplicate", "link", "changed", "missing", "truncated", "oversized"]
)
def test_invalid_zip_is_not_partially_restored(workspace, tmp_path, kind, monkeypatch):
    good = tmp_path / "good.zip"
    backup_workspace(workspace, good)
    bad = tmp_path / "bad.zip"
    with ZipFile(good) as source, ZipFile(bad, "w") as archive:
        for name in source.namelist():
            if name == "info.toml" and kind == "missing":
                continue
            if name == "info.toml" and kind == "changed":
                archive.writestr(name, b"changed")
            else:
                archive.writestr(name, source.read(name))
        if kind == "duplicate":
            archive.writestr("exercises/strings/STRINGS01.py", "pass")
        if kind == "link":
            member = ZipInfo("drafts/link.py")
            member.external_attr = 0o120777 << 16
            archive.writestr(member, "../../target")
    if kind == "truncated":
        bad.write_bytes(b"PK")
    if kind == "oversized":
        monkeypatch.setattr(backup, "_MAX_TOTAL", 100)
    before = set(tmp_path.iterdir())
    with pytest.raises(ValueError):
        backup.inspect_backup(bad)
    with pytest.raises(ValueError):
        restore_workspace(bad, tmp_path / "new")
    assert set(tmp_path.iterdir()) == before


def test_bad_workspace_leaves_no_partial_zip(workspace, tmp_path):
    path = tmp_path / "bad.zip"
    (workspace / "state.json").write_bytes(b"{")
    with pytest.raises(StateReadError):
        backup_workspace(workspace, path)
    assert not path.exists()


def test_recovery_requires_confirmation_and_preserves_damaged_bytes(workspace, capsys):
    path, first = _record(workspace)
    previous = workspace / PREVIOUS_STATE
    with State.load(workspace).edit():
        pass
    assert previous.read_bytes() == first
    with pytest.raises(ValueError, match="正常读取"):
        recover_progress(workspace, confirm=True)
    path.write_bytes(b"\x00broken")
    args = ["-w", str(workspace), "recover"]
    main(args)
    assert "尚未恢复" in capsys.readouterr().out
    assert path.read_bytes() == b"\x00broken"
    assert not list(workspace.glob("state-damaged-*.json"))
    report, ok = run_doctor(workspace)
    assert not ok and "recover" in report.plain
    main([*args, "--yes"])
    assert "已保留原件" in capsys.readouterr().out
    assert path.read_bytes() == previous.read_bytes() == first
    assert [p.read_bytes() for p in workspace.glob("state-damaged-*.json")] == [
        b"\x00broken"
    ]
    assert State.load(workspace).current_id == "strings01"


def test_recovery_keeps_progress_restored_by_another_program(workspace, monkeypatch):
    path, _ = _record(workspace)
    path.write_bytes(b"broken")
    latest = b'{"completed":["strings01"],"changed":true}'
    sync = backup.os.fsync

    def restored_elsewhere(fd):
        sync(fd)
        path.write_bytes(latest)

    monkeypatch.setattr(backup.os, "fsync", restored_elsewhere)
    with pytest.raises(ValueError, match="其他窗口"):
        recover_progress(workspace, confirm=True)
    assert path.read_bytes() == latest
    (damaged,) = workspace.glob("state-damaged-*.json")
    assert damaged.read_bytes() == b"broken"


def test_missing_progress_is_not_silently_reset(workspace):
    path, first = _record(workspace)
    path.unlink()
    with pytest.raises(StateReadError):
        State.load(workspace)
    count, copy = recover_progress(workspace, confirm=True)
    assert count == 2 and copy is None and path.read_bytes() == first
    path.write_bytes(b"{")
    (workspace / PREVIOUS_STATE).write_bytes(b"[]")
    with pytest.raises(ValueError, match="也已损坏"):
        recover_progress(workspace, confirm=True)
    assert path.read_bytes() == b"{"


def test_failed_backup_write_leaves_progress_and_memory_unchanged(
    workspace, monkeypatch
):
    path, first = _record(workspace)
    current = State.load(workspace)
    original = path.read_bytes()
    replace = Path.replace

    def fail_previous(self, target):
        if target.name == PREVIOUS_STATE:
            raise PermissionError("备份只读")
        return replace(self, target)

    monkeypatch.setattr(Path, "replace", fail_previous)
    with pytest.raises(PermissionError), current.edit() as edited:
        edited.mark_done("variables02")
    assert path.read_bytes() == original
    assert (workspace / PREVIOUS_STATE).read_bytes() == first
    assert not current.is_done("variables02")


@pytest.mark.parametrize(
    "record",
    [
        {"completed": "variables01"},
        {"favorites": [1]},
        {"current": {}},
        {"mistakes": None},
        {"daily_goals": {"new": True}},
        {"daily_goals": {"review": -1}},
        {"failure_counts": {"a": -1}},
        {"activity": {"2026-01-01": {"passed": "3"}}},
        {"daily": {"2026-01-01": {"x": []}}},
        {"progress": {"x": {"help_counts": [1]}}},
        {"progress": {"x": {"stage": 100}}},
        {"progress": {"x": {"help_used": "yes"}}},
    ],
)
def test_bad_progress_rejected_before_edits(workspace, record):
    path = workspace / "state.json"
    original = json.dumps(record).encode()
    path.write_bytes(original)
    with pytest.raises(StateReadError):
        State.load(workspace)
    assert path.read_bytes() == original
    assert not (workspace / PREVIOUS_STATE).exists()


def test_unknown_fields_and_ids_survive_edits(workspace):
    path = workspace / "state.json"
    path.write_text(
        json.dumps(
            {
                "completed": ["old"],
                "unknown": {"key": 3},
                "progress": {"old": {"extra": 7}},
                "daily_goals": {"later": 10},
            }
        ),
        encoding="utf-8",
    )
    with State.load(workspace).edit() as state:
        state.record_help("old", 1)
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["completed"] == ["old"] and record["unknown"] == {"key": 3}
    assert record["progress"]["old"]["extra"] == 7
    assert record["daily_goals"]["later"] == 10


@pytest.mark.parametrize(
    "data",
    [
        b'{"completed":["variables01"],"completed":[]}',
        b'{"daily_goals":{"review":8,"review":0}}',
        b'{"activity":{"2026-01-02":{"passed":4},"20260102":{"failed":2}}}',
        b'{"daily":{"20260102":{"a":"new"},"2026-01-02":{"b":"review"}}}',
        b'{"current":"\\ud800"}',
        b'{"progress":{"variables01":{"future":NaN}}}',
    ],
)
def test_unreadable_or_ambiguous_records_never_replace_the_last_good_copy(
    workspace, data
):
    path, previous = _record(workspace)
    path.write_bytes(data)
    with pytest.raises(StateReadError):
        State.load(workspace)
    assert (
        path.read_bytes() == data
        and (workspace / PREVIOUS_STATE).read_bytes() == previous
    )


@pytest.mark.parametrize("change", ["answer", "state", "draft"])
def test_external_write_during_backup_is_not_silently_lost(
    workspace, tmp_path, monkeypatch, change
):
    path, _ = _record(workspace)
    output = tmp_path / "edited.zip"
    write = ZipFile.writestr
    answer = workspace / "exercises/variables/variables01.py"
    draft = workspace / "drafts/late.py"

    def save_elsewhere(archive, name, data):
        write(archive, name, data)
        if name == "exercises/variables/variables01.py":
            if change == "answer":
                answer.write_bytes(answer.read_bytes().replace(b"35", b"36"))
            elif change == "state":
                path.write_bytes(b'{"completed":["variables02"]}')
            else:
                draft.parent.mkdir()
                draft.write_bytes(b"# my draft")

    monkeypatch.setattr(ZipFile, "writestr", save_elsewhere)
    with pytest.raises(ValueError, match="修改|变化"):
        backup_workspace(workspace, output)
    assert not output.exists()
    if change == "answer":
        assert b"36" in answer.read_bytes()
    elif change == "state":
        assert State.load(workspace).completed == {"variables02"}
    else:
        assert draft.read_bytes() == b"# my draft"


@pytest.mark.parametrize("recorded", [True, False])
def test_archive_preview_is_read_only_and_reports_course_progress(
    workspace, tmp_path, capsys, monkeypatch, recorded
):
    if recorded:
        _record(workspace)
    marker = tmp_path / "executed"
    code = f"open({str(marker)!r}, 'w')"
    (workspace / "checks/variables/variables01.py").write_text(code, encoding="utf-8")
    (workspace / "drafts").mkdir()
    (workspace / "drafts/一.py").write_bytes(b"draft")
    source = tmp_path / "备份.zip"
    count = backup_workspace(workspace, source)
    before = set(tmp_path.rglob("*"))
    with monkeypatch.context() as patch:
        patch.setattr(
            backup, "TemporaryDirectory", lambda **kw: pytest.fail("不应解压")
        )
        main(["restore", str(source), "--preview"])
        info = backup.inspect_backup(source)
    output = capsys.readouterr().out
    assert "仅预览" in output
    assert ("通过 1/3 题" if recorded else "尚无学习记录") in output
    assert info.has_progress == info.has_previous == recorded
    assert info.exercises == 3 and info.drafts == 1 and info.files == count
    assert not marker.exists() and set(tmp_path.rglob("*")) == before
    assert restore_workspace(source, tmp_path / "副本", expected=info) == count


def test_preview_and_restore_cannot_be_requested_together(workspace, tmp_path):
    source, destination = tmp_path / "备份.zip", tmp_path / "学习"
    backup_workspace(workspace, source)
    with pytest.raises(SystemExit) as exc:
        main(["restore", str(source), "--preview", "--path", str(destination)])
    assert exc.value.code == 2 and not destination.exists()


def test_restore_does_not_use_a_different_backup_after_preview(workspace, tmp_path):
    archive = tmp_path / "one.zip"
    backup_workspace(workspace, archive)
    info = backup.inspect_backup(archive)
    (workspace / "exercises/variables/variables01.py").write_bytes(b"# later")
    new = tmp_path / "two.zip"
    backup_workspace(workspace, new)
    new.replace(archive)
    destination = tmp_path / "previewed"
    with pytest.raises(ValueError, match="预览后"):
        restore_workspace(archive, destination, expected=info)
    assert not destination.exists()


@pytest.mark.parametrize("child", ["drafts/x.py/one.py", "drafts/X.py/two.py"])
def test_preview_rejects_file_used_as_folder(workspace, tmp_path, child):
    first = tmp_path / "ok.zip"
    backup_workspace(workspace, first)
    second = tmp_path / "invalid.zip"
    with ZipFile(first) as source, ZipFile(second, "w") as archive:
        index = json.loads(source.read("qiaoma-backup.json"))
        for name in index["files"]:
            archive.writestr(name, source.read(name))
        for name in (child, "drafts/x.py"):
            archive.writestr(name, b"# draft")
            index["files"][name] = sha256(b"# draft").hexdigest()
        archive.writestr("qiaoma-backup.json", json.dumps(index))
    with pytest.raises(ValueError, match="冲突"):
        backup.inspect_backup(second)
    target = tmp_path / "restored"
    with pytest.raises(ValueError, match="冲突"):
        restore_workspace(second, target)
    assert not target.exists()


def test_bad_home_path_reports_a_cli_error_without_traceback(
    tmp_path, capsys, monkeypatch
):
    def missing_home(self):
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.setattr(Path, "expanduser", missing_home)
    with pytest.raises(SystemExit) as error:
        main(["restore", "~/backup.zip", "--preview"])
    assert error.value.code == 1
    assert "目录" in capsys.readouterr().out
