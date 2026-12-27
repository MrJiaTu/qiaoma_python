"""不同工作目录、Windows 文本格式和本地练习文件的回归检查。"""

from codecs import BOM_UTF8
from shutil import copyfile

import pytest

from qiaoma.core.manifest import Exercise, load_manifest, reference_code
from qiaoma.core.runner import run_check
from qiaoma.core.state import State
from qiaoma.core.workspace import packaged_curriculum


def windows_text(text: str) -> bytes:
    return BOM_UTF8 + text.replace("\n", "\r\n").encode("utf-8")


def test_bom_metadata_and_state(workspace):
    manifest = load_manifest(workspace)
    path = workspace / "info.toml"
    path.write_bytes(windows_text(path.read_text(encoding="utf-8")))
    (workspace / "state.json").write_bytes(
        windows_text('{"completed":["variables01"]}')
    )
    assert load_manifest(workspace) == manifest
    assert State.load(workspace).is_done("variables01")


def test_bom_crlf_and_spaces_keep_feedback_and_original_bytes(workspace, monkeypatch):
    folder = workspace.rename(workspace.parent / "练习 路径 (甲)")
    monkeypatch.chdir(folder.parent)
    ex = load_manifest(folder).exercise("variables01")
    answer = ex.path(folder)
    check = ex.check_path(folder)
    check.write_bytes(windows_text('assert change == 65, "答案错误"\n'))
    answer.write_bytes(windows_text("# 我还没做完\nchange = 65\n"))
    assert run_check(folder, ex).status == "blocked"
    answer.write_bytes(windows_text("# 测试\nchange = 1 / 0\n"))
    result = run_check(folder, ex)
    assert "第 2 行" in result.message and "ZeroDivisionError" in result.message

    source = windows_text("# 余额\nchange = 65\n")
    answer.write_bytes(source)
    assert run_check(folder, ex).passed
    assert answer.read_bytes() == source


@pytest.mark.parametrize("bad_file", ["answer", "check"])
def test_invalid_utf8_is_not_a_failed_attempt(workspace, bad_file):
    ex = load_manifest(workspace).exercise("variables01")
    path = ex.path(workspace) if bad_file == "answer" else ex.check_path(workspace)
    path.write_bytes(b"\xff\xfe\x00")
    result = run_check(workspace, ex)
    assert result.internal_error and not result.counts_as_attempt
    assert "UTF-8" in result.message


def _copy_official_answer(folder, exercise_id):
    root = packaged_curriculum()
    ex = load_manifest(root).exercise(exercise_id)
    ex.path(folder).parent.mkdir(parents=True)
    ex.check_path(folder).parent.mkdir(parents=True)
    ex.path(folder).write_bytes(windows_text(reference_code(ex)))
    copyfile(ex.check_path(root), ex.check_path(folder))
    return ex


@pytest.mark.parametrize("exercise_id", ["closures08", "variables01"])
def test_replayed_inputs_allow_bom(tmp_path, exercise_id):
    ex = _copy_official_answer(tmp_path, exercise_id)
    result = run_check(tmp_path, ex)
    assert result.passed, result.message


@pytest.mark.parametrize(
    "exercise_id, filename",
    [
        ("files01", "ledger.txt"),
        ("files07", "health档案.txt"),
        ("exceptions05", "不存在的档案.txt"),
        ("generators08", "log.txt"),
        ("context05", "不存在的缓存.tmp"),
        ("context07", "tmp_build/a.txt"),
    ],
)
def test_builtin_file_exercises_do_not_touch_personal_files(
    tmp_path, exercise_id, filename
):
    ex = _copy_official_answer(tmp_path, exercise_id)
    existing = tmp_path / filename
    existing.parent.mkdir(exist_ok=True)
    existing.write_bytes(b"my data")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    result = run_check(tmp_path, ex)
    assert result.passed, result.message
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_temporary_files_cleaned_on_failure_and_custom_checker_used(tmp_path):
    ex = _copy_official_answer(tmp_path, "files01")
    ex.check_path(tmp_path).write_text(
        "from pathlib import Path\n"
        'assert Path("exercises/files/files01.py").exists()\n'
        'assert False, "自定义检查"\n',
        encoding="utf-8",
    )
    result = run_check(tmp_path, ex)
    assert result.counts_as_attempt and "自定义检查" in result.message
    assert not (tmp_path / "ledger.txt").exists()


def test_custom_exercise_can_still_read_workspace_fixture(workspace):
    ex = Exercise("files01", "files", "本地作业")
    ex.path(workspace).parent.mkdir()
    ex.check_path(workspace).parent.mkdir()
    (workspace / "data.txt").write_text("42", encoding="utf-8")
    ex.path(workspace).write_text('n = int(open("data.txt").read())', encoding="utf-8")
    ex.check_path(workspace).write_text("assert n == 42", encoding="utf-8")
    assert run_check(workspace, ex).passed


@pytest.mark.parametrize(
    "exercise_id, filename", [("files01", "ledger.txt"), ("generators08", "log.txt")]
)
def test_renaming_a_builtin_task_keeps_its_sample_files_isolated(
    tmp_path, exercise_id, filename
):
    from dataclasses import replace

    exercise = replace(
        _copy_official_answer(tmp_path, exercise_id), title="我的文件练习"
    )
    checker = exercise.check_path(tmp_path)
    checker.write_bytes(windows_text(checker.read_text(encoding="utf-8")))
    personal = tmp_path / filename
    personal.write_bytes(b"personal notes")
    result = run_check(tmp_path, exercise)
    assert personal.read_bytes() == b"personal notes"
    assert result.passed, result.message
