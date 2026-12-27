"""逐题验收报告使用内置题面，不嵌入答案、错误详情或外部资源。"""

from dataclasses import replace
from pathlib import Path
from runpy import run_path

from qiaoma.core.manifest import load_manifest

REPORT = run_path(
    str(Path(__file__).resolve().parents[1] / "tools/audit_curriculum.py")
)["course_report"]


def test_course_report_escapes_text_and_handles_issues(workspace):
    course = load_manifest(workspace)
    exercise = course.exercises[0] = replace(
        course.exercises[0], title='提交 "A" <script>other()</script>'
    )
    exercise.path(workspace).write_text('x = "<b>题目</b>"', encoding="utf-8")
    exercise.check_path(workspace).write_text("private_check = 2", encoding="utf-8")
    row = {
        "id": exercise.id,
        "cases": 1,
        "scenarios": ["边界 < 1"],
        "original": "blocked",
        "starter": "failed",
        "blank": "failed",
        "solution": "passed",
        "constant": "failed",
        "issues": [],
    }
    html = REPORT(course, [row], workspace)
    assert "5 项符合预期" in html and "写死结果 · 未通过" in html
    assert "边界 &lt; 1" in html and "private_check" not in html
    assert "&lt;b&gt;题目&lt;/b&gt;" in html and "&lt;script&gt;" in html
    assert html.count("<script>") == 1 and "default-src 'none'" in html
    assert not any(
        x in html for x in ("fetch(", "XMLHttpRequest", "https://", "http://")
    )
    del row["constant"]
    row.update(cases=0, scenarios=[], solution="failed", issues=["private_error"])
    html = REPORT(course, [row], workspace)
    assert "需复核 · 1 项异常" in html and "参考解答 · 未通过" in html
    assert "未收到场景结果" in html and "private_error" not in html
    assert "项符合预期" not in html and "写死结果 ·" not in html
