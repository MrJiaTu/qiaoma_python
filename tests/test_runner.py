"""runner 模块测试：子进程判题。"""

from __future__ import annotations

from pathlib import Path

import pytest

from qiaoma.core.manifest import load_manifest
from qiaoma.core.runner import run_check


def test_passing_exercise(workspace: Path):
    manifest = load_manifest(workspace)
    result = run_check(workspace, manifest.exercise("variables01"))
    assert result.status == "passed"


def test_blocked_by_not_done_marker(workspace: Path):
    manifest = load_manifest(workspace)
    result = run_check(workspace, manifest.exercise("variables02"))
    assert result.status == "blocked"
    assert "我还没做完" in result.message


def test_failing_check_reports_message(workspace: Path):
    manifest = load_manifest(workspace)
    result = run_check(workspace, manifest.exercise("strings01"))
    assert result.status == "failed"
    assert "故意失败的检查" in result.message


def test_runtime_error_is_failed(workspace: Path):
    manifest = load_manifest(workspace)
    ex = manifest.exercise("variables01")
    ex.path(workspace).write_text("x = 1 / 0\n", encoding="utf-8")
    result = run_check(workspace, ex)
    assert result.status == "failed"
    assert "ZeroDivisionError" in result.message


def test_hangs_are_timed_out(workspace: Path):
    manifest = load_manifest(workspace)
    ex = manifest.exercise("variables01")
    ex.path(workspace).write_text("while True:\n    pass\n", encoding="utf-8")
    result = run_check(workspace, ex, timeout=2)
    assert result.status == "failed"
    assert "超时" in result.message


@pytest.mark.parametrize("newline", ["\r\n", "\n", "\r"])
def test_review_copy_reports_original_line_numbers(workspace, newline):
    ex = load_manifest(workspace).exercise("variables01")
    original = ex.path(workspace).read_bytes()
    draft = newline.join(["# 第一行", "change = 1 / 0", ""])
    result = run_check(workspace, ex, draft=draft)
    assert result.status == "failed" and "第 2 行" in result.message
    assert ex.path(workspace).read_bytes() == original


@pytest.mark.parametrize("start", ["\ufeff", "# 注释\r"])
def test_review_copy_marker_with_bom_or_legacy_line_break(workspace, start):
    ex = load_manifest(workspace).exercise("variables01")
    result = run_check(workspace, ex, draft=start + "# 我还没做完\r\nchange = 65")
    assert result.status == "blocked"
