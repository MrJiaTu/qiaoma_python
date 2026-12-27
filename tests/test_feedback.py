"""新手反馈只显示可编辑的题目行，不展示隐藏检查的源码。"""

from __future__ import annotations

from pathlib import Path

import pytest

from qiaoma.core.manifest import load_manifest
from qiaoma.core.runner import run_check


@pytest.mark.parametrize(
    "source, name, tip",
    [
        ("change = (", "SyntaxError", "括号"),
        ("  change = 65", "IndentationError", "缩进"),
        ("change = money", "NameError", "拼写"),
        ("change = 2 + '3'", "TypeError", "类型"),
        ("change = int('a')", "ValueError", "格式"),
        ("change = [0][1]", "IndexError", "下标"),
        ("change = {}['missing']", "KeyError", "键"),
        ("change = 1 / 0", "ZeroDivisionError", "除数"),
    ],
)
def test_explains_error_at_learner_line(workspace: Path, source, name, tip):
    ex = load_manifest(workspace).exercise("variables01")
    ex.path(workspace).write_text("# 饭卡\n" + source + "\n", encoding="utf-8")
    result = run_check(workspace, ex)
    assert result.status == "failed"
    assert name in result.message and tip in result.message
    assert "第 2 行" in result.message
    assert "Traceback" not in result.message


def test_shows_innermost_learner_line_when_called_from_check(workspace: Path):
    ex = load_manifest(workspace).exercise("variables01")
    ex.path(workspace).write_text(
        "def price(n):\n    return 12 / n\n", encoding="utf-8"
    )
    ex.check_path(workspace).write_text("assert price(0) == 4\n", encoding="utf-8")
    result = run_check(workspace, ex)
    assert result.status == "failed"
    assert "第 2 行" in result.message and "ZeroDivisionError" in result.message
    assert "price(0)" not in result.message and str(workspace) not in result.message


def test_missing_answer_name_in_check_has_no_misleading_line_number(workspace: Path):
    ex = load_manifest(workspace).exercise("variables01")
    ex.path(workspace).write_text("chagne = 65\n", encoding="utf-8")
    result = run_check(workspace, ex)
    assert "NameError" in result.message and "change" in result.message
    assert "第 1 行" not in result.message and "== 65" not in result.message


def test_empty_assertion_has_concrete_advice(workspace: Path):
    ex = load_manifest(workspace).exercise("variables01")
    ex.check_path(workspace).write_text("assert change == 42\n", encoding="utf-8")
    result = run_check(workspace, ex)
    assert "检查未通过" in result.message and "题目" in result.message
    assert "42" not in result.message


@pytest.mark.parametrize(
    "source", ["import sys; sys.exit(0)", "import os; os._exit(0)"]
)
def test_early_exit_is_not_a_pass(workspace: Path, source):
    ex = load_manifest(workspace).exercise("variables01")
    ex.path(workspace).write_text(source, encoding="utf-8")
    result = run_check(workspace, ex)
    assert result.status == "failed" and "退出" in result.message


@pytest.mark.parametrize("missing", ["exercise", "check"])
def test_missing_files_do_not_count_as_attempts(workspace: Path, missing):
    ex = load_manifest(workspace).exercise("variables01")
    path = ex.path(workspace) if missing == "exercise" else ex.check_path(workspace)
    path.unlink()
    result = run_check(workspace, ex)
    assert result.status == "failed" and not result.counts_as_attempt


def test_only_real_checks_count_toward_stats(workspace: Path):
    manifest = load_manifest(workspace)
    assert run_check(workspace, manifest.exercise("variables01")).counts_as_attempt
    assert not run_check(workspace, manifest.exercise("variables02")).counts_as_attempt
    assert run_check(workspace, manifest.exercise("strings01")).counts_as_attempt


def test_bad_check_source_is_not_a_learner_mistake(workspace: Path):
    ex = load_manifest(workspace).exercise("variables01")
    ex.check_path(workspace).write_text("assert secret ==\n", encoding="utf-8")
    result = run_check(workspace, ex)
    assert not result.counts_as_attempt and result.status == "failed"
    assert "secret" not in result.message and "检查文件" in result.message


def test_subprocess_failure_does_not_count(workspace: Path, monkeypatch):
    def unavailable(*args, **kwargs):
        raise OSError("无法启动 Python")

    monkeypatch.setattr("qiaoma.core.runner.subprocess.run", unavailable)
    result = run_check(workspace, load_manifest(workspace).exercise("variables01"))
    assert not result.counts_as_attempt and result.status == "failed"
    assert "判题出错" in result.message


def test_learner_output_does_not_mask_result(workspace: Path):
    ex = load_manifest(workspace).exercise("variables01")
    ex.path(workspace).write_text(
        "import sys\nprint('noise', file=sys.stderr)\nchange = 0\n", encoding="utf-8"
    )
    result = run_check(workspace, ex)
    assert result.status == "failed" and result.counts_as_attempt
    assert "找零应为 65 元" in result.message and "noise" not in result.message


@pytest.mark.parametrize("using_cases", [False, True])
def test_missing_checker_dependency_is_not_a_learner_error(workspace, using_cases):
    ex = load_manifest(workspace).exercise("variables01")
    source = "import missing_checker_module\nassert change == 65\n"
    if using_cases:
        source = 'with _check_cases.case("原例"):\n' + "".join(
            "    " + line for line in source.splitlines(keepends=True)
        )
    ex.check_path(workspace).write_text(source, encoding="utf-8")
    result = run_check(workspace, ex)
    assert result.internal_error and not result.counts_as_attempt
    assert (
        "检查文件" in result.message and "missing_checker_module" not in result.message
    )


def test_missing_import_in_learner_function_still_reports_the_learner_line(workspace):
    ex = load_manifest(workspace).exercise("variables01")
    ex.path(workspace).write_text(
        "def f():\n    import missing_local_module\n", encoding="utf-8"
    )
    ex.check_path(workspace).write_text("assert f() == 1\n", encoding="utf-8")
    result = run_check(workspace, ex)
    assert result.counts_as_attempt and "第 2 行" in result.message


def test_input_has_an_offline_check_explanation(workspace):
    ex = load_manifest(workspace).exercise("variables01")
    ex.path(workspace).write_text("change = input()\n", encoding="utf-8")
    result = run_check(workspace, ex)
    assert result.counts_as_attempt and "第 1 行" in result.message
    assert "键盘" in result.message and "input" in result.message
