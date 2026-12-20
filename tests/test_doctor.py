"""自检应发现常见故障，不运行或改写学员文件。"""

from __future__ import annotations

import os
from importlib import metadata
from io import StringIO
from types import SimpleNamespace

import pytest
from rich.console import Console

from qiaoma.core import doctor
from qiaoma.core.runner import CheckResult


def test_first_run_uses_only_a_disposable_sample(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    real_check = doctor.run_check
    checked = []

    def check(root, exercise):
        assert root != tmp_path and exercise.check_path(root).is_file()
        checked.append(root)
        return real_check(root, exercise)

    monkeypatch.setattr(doctor, "run_check", check)
    report, ok = doctor.run_doctor(None)
    assert ok and checked and not checked[0].exists()
    assert not list(tmp_path.iterdir())
    for label in ("Python", "Rich", "Textual", "Pygments", "293", "32", "qiaoma start"):
        assert label in report.plain
    assert "判题" in report.plain and "未初始化" in report.plain


def test_workspace_is_read_only_and_private(workspace, tmp_path):
    marker = tmp_path / "should-not-exist"
    source = f"from pathlib import Path\nPath({str(marker)!r}).touch()\n"
    for folder in ("exercises", "checks"):
        (workspace / folder / "variables/variables01.py").write_text(
            source, encoding="utf-8"
        )
    (workspace / "state.json").write_text(
        '{"completed":["private-id"]}', encoding="utf-8"
    )

    def contents():
        return {p: p.read_bytes() for p in workspace.rglob("*") if p.is_file()}

    before = contents()
    report, ok = doctor.run_doctor(workspace)
    assert ok and contents() == before and not marker.exists()
    assert "学习进度" in report.plain
    assert all(
        s not in report.plain for s in ("private-id", "should-not-exist", str(tmp_path))
    )


@pytest.mark.parametrize(
    ("target", "data", "message"),
    [
        ("state.json", '{"PRIVATE"', "state.json"),
        ("state.json", '{"activity":{"PRIVATE":{}}}', "state.json"),
        ("info.toml", "PRIVATE = [", "info.toml"),
        ("info.toml", "", "info.toml"),
        ("checks/strings/strings01.py", None, "qiaoma init"),
        ("exercises/variables/variables02.py", None, "qiaoma init"),
    ],
)
def test_read_errors_have_actionable_advice(workspace, target, data, message):
    path = workspace / target
    if data is None:
        path.unlink()
    else:
        path.write_text(data, encoding="utf-8")
    report, ok = doctor.run_doctor(workspace)
    assert not ok and message in report.plain and "PRIVATE" not in report.plain
    assert (path.read_text(encoding="utf-8") if path.exists() else None) == data


def test_explicit_missing_workspace_is_not_created(tmp_path):
    directory = tmp_path / "missing"
    report, ok = doctor.run_doctor(directory)
    assert not ok and "工作区" in report.plain and not directory.exists()


def test_reports_multiple_problems_together(monkeypatch, tmp_path):
    monkeypatch.setattr(doctor, "packaged_curriculum", lambda: tmp_path)
    monkeypatch.setattr(
        doctor,
        "run_check",
        lambda *_: CheckResult("failed", "PRIVATE", internal_error=True),
    )

    def missing(name):
        raise metadata.PackageNotFoundError(name)

    monkeypatch.setattr(metadata, "version", missing)
    report, ok = doctor.run_doctor(None)
    assert not ok
    assert (
        "内置课程" in report.plain and "判题" in report.plain and "依赖" in report.plain
    )
    assert "PRIVATE" not in report.plain


@pytest.mark.parametrize("tty", [True, False])
def test_narrow_and_redirected_output(monkeypatch, tty):
    stream = SimpleNamespace(encoding="utf-8", isatty=lambda: tty)
    monkeypatch.setattr(doctor.sys, "stdout", stream)
    monkeypatch.setattr(
        doctor.shutil, "get_terminal_size", lambda: os.terminal_size((36, 14))
    )
    report, ok = doctor.run_doctor(None)
    assert ok and "UTF-8" in report.plain
    assert ("36 × 14" if tty else "重定向") in report.plain
    console = Console(width=36, file=StringIO())
    with console.capture() as capture:
        console.print(report)
    assert "qiaoma start" in capture.get()


@pytest.mark.parametrize("encoding", ["gbk", "ascii"])
def test_legacy_output_encodings(monkeypatch, encoding):
    stream = SimpleNamespace(encoding=encoding, isatty=lambda: False)
    monkeypatch.setattr(doctor.sys, "stdout", stream)
    report, ok = doctor.run_doctor(None)
    assert ok and "qiaoma start" in report.plain
    assert report.plain.encode(encoding)
    if encoding == "gbk":
        assert "GBK" in report.plain and "内置课程" in report.plain
    else:
        assert "PYTHONIOENCODING=utf-8" in report.plain


def test_temp_directory_error_is_reported_without_paths(monkeypatch):
    def denied(**kwargs):
        raise PermissionError("PRIVATE folder")

    monkeypatch.setattr(doctor, "TemporaryDirectory", denied)
    report, healthy = doctor.run_doctor(None)
    assert not healthy and "临时目录权限" in report.plain
    assert "PRIVATE" not in report.plain
