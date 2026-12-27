"""离线审查内置课程。在独立副本中执行可信题面、空答案和参考解答。"""

from __future__ import annotations

import argparse
import ast
import json
import platform
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import escape
from pathlib import Path
from string import Template

from rich.cells import cell_len

from qiaoma import __version__
from qiaoma.core.manifest import (
    DIFFICULTIES,
    Exercise,
    Manifest,
    load_manifest,
    reference_code,
)
from qiaoma.core.originals_v1 import ORIGINALS
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import packaged_curriculum

MARKER = "# 我还没做完"
ROOT = packaged_curriculum()
PROBES = {
    "original": ("保留标记", "blocked"),
    "starter": ("只删标记", "failed"),
    "blank": ("空文件", "failed"),
    "solution": ("参考解答", "passed"),
    "constant": ("写死结果", "failed"),
}
STATUS = {"blocked": "拦截", "failed": "未通过", "passed": "通过"}


def constant_probe(check: str, solution: str) -> str | None:
    """对能直接读取原例答案的分场景题，模拟初学者把第一个结果写成常量。"""
    for node in ast.walk(ast.parse(check)):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "_check_cases"
            and len(node.args) >= 2
            and isinstance(node.args[1], ast.List)
            and node.args[1].elts
        ):
            continue
        try:
            output = ast.literal_eval(node.args[0])
            _, inputs, first = ast.literal_eval(node.args[1].elts[0])
            function = next(
                (
                    ast.literal_eval(k.value)
                    for k in node.keywords
                    if k.arg == "function"
                ),
                None,
            )
        except (ValueError, TypeError):
            continue
        if inputs is not None:
            continue
        if function and function.isidentifier():
            return (
                f"{solution}\ndef {function}(*args, **kwargs):\n    return {first!r}\n"
            )
        names = (output,) if isinstance(output, str) else output
        if isinstance(names, tuple) and all(
            isinstance(n, str) and n.isidentifier() for n in names
        ):
            return f"{solution}\n{', '.join(names)} = {first!r}\n"
    return None


def review(ex: Exercise) -> dict:
    text = ex.path(ROOT).read_text(encoding="utf-8")
    solution = reference_code(ex)
    check = ex.check_path(ROOT).read_text(encoding="utf-8")
    issues = []
    if ex.difficulty not in DIFFICULTIES or not ex.title.strip():
        issues.append("题名或难度异常")
    if len(ex.hints) != 2 or len({h.strip() for h in ex.hints if h.strip()}) != 2:
        issues.append("需提供两级不同的提示")
    if text.splitlines().count(MARKER) != 1:
        issues.append("未完成标记行数量异常")
    prompt, _, _ = text.partition(MARKER)
    if not prompt.strip() or any(cell_len(line) > 72 for line in prompt.splitlines()):
        issues.append("题面为空或超过 72 列")
    if not check.strip() or not solution.strip():
        issues.append("检查或参考解答为空")
    results = {}
    scenarios = []
    variants = {
        "original": text,
        "starter": text.replace(MARKER, "", 1),
        "blank": "",
        "solution": solution,
    }
    if (constant := constant_probe(check, solution)) is not None:
        variants["constant"] = constant
    for key, draft in variants.items():
        expected = PROBES[key][1]
        result = run_check(ROOT, ex, timeout=15, draft=draft)
        results[key] = result.status
        if key == "solution":
            scenarios = [case.name.strip() for case in result.cases]
            if not scenarios or not all(scenarios):
                issues.append("缺少有名称的检查场景")
            if len(scenarios) != len(set(scenarios)):
                issues.append("同一道题的检查场景重名")
            if not all(case.passed for case in result.cases):
                issues.append("参考解答有未通过的检查场景")
        if (
            result.status != expected
            or result.internal_error
            or result.message.startswith(("执行超时", "程序提前退出"))
        ):
            issues.append(
                f"{key} 预期 {expected}，实际 {result.status} · {result.message}"
            )
    return dict(
        id=ex.id,
        topic=ex.topic,
        title=ex.title,
        cases=len(scenarios),
        scenarios=scenarios,
        **results,
        issues=issues,
    )


def course_report(course: Manifest, rows: list[dict], root: Path) -> str:
    """把同一次验收的结果和题面做成可离线检索的单页。错误详情只写入 JSON。"""
    topics = {topic.id: topic for topic in course.topics}
    options = "".join(
        f'<option value="{escape(topic.id)}">{escape(topic.track)} · {escape(topic.name)}</option>'
        for topic in topics.values()
    )
    details = []
    checks = 0
    for row in rows:
        ex = course.exercise(row["id"])
        topic = topics[ex.topic]
        probes = []
        for key, (label, expected) in PROBES.items():
            if key in row:
                value = row[key]
                style = "good" if value == expected else "changed"
                probes.append(
                    f'<span class="{style}">{label} · {STATUS.get(value, "异常")}</span>'
                )
        checks += len(probes)
        flags = ["single" if row["cases"] == 1 else "multiple"] if row["cases"] else []
        if "constant" in row:
            flags.append("constant")
        changes = []
        for folder, key, label in (
            ("checks", "judge", "判题"),
            ("exercises", "prompt", "题面"),
        ):
            if f"{folder}/{ex.topic}/{ex.id}.py" in ORIGINALS:
                flags.append(key)
                changes.append(label)
        summary = f"<small>{'、'.join(changes)}已更新</small>" if changes else ""
        if row["issues"]:
            flags.append("issues")
            result = (
                f'<span class="changed">需复核 · {len(row["issues"])} 项异常</span>'
            )
        else:
            result = f'<span class="good">✓ {len(probes)} 项符合预期</span>'
        scenarios = row["scenarios"]
        terms = " ".join(
            [
                ex.id,
                ex.title,
                ex.topic,
                topic.name,
                topic.track,
                ex.difficulty,
                *scenarios,
            ]
        )
        prompt = ex.path(root).read_text(encoding="utf-8-sig").rstrip()
        labels = "　·　".join(map(escape, scenarios)) or "未收到场景结果"
        details.append(
            f'<details data-topic="{escape(ex.topic)}" data-search="{escape(terms.lower())}" '
            f'data-flags="{" ".join(flags)}" data-tests="{len(probes)}" data-cases="{row["cases"]}">'
            f"<summary><span><b>{escape(ex.title)}</b><code>{escape(ex.id)}</code></span>"
            f"<span>{escape(topic.name)}<small>{escape(topic.track)} · {escape(ex.difficulty)}</small></span>"
            f"<span>{row['cases']} 个场景{summary}</span>{result}</summary>"
            f'<div class="detail"><div class="tests">{"".join(probes)}</div>'
            f"<b>检查场景</b><p>{labels}</p><b>练习原文</b><pre>{escape(prompt)}</pre></div></details>"
        )
    failures = sum(bool(row["issues"]) for row in rows)
    template = (
        Path(__file__).with_name("course_report.html").read_text(encoding="utf-8")
    )
    return Template(template).substitute(
        version=escape(__version__),
        date=date.today().isoformat(),
        total=len(rows),
        checks=f"{checks:,}",
        topics=len(topics),
        cases=sum(row["cases"] for row in rows),
        probes=sum("constant" in row for row in rows),
        failures=failures,
        class_name="changed" if failures else "good",
        exercises="\n".join(details),
        runtime=escape(f"{platform.system()} · Python {platform.python_version()}"),
        options=options,
    )


def audit(jobs: int, output: Path | None, html: Path | None = None) -> int:
    course = load_manifest(ROOT)
    expected = {f"{ex.topic}/{ex.id}.py" for ex in course.exercises}
    if len(expected) != 293 or len({ex.id for ex in course.exercises}) != 293:
        raise ValueError("请核对课程题数与题号唯一性")
    for folder in ("exercises", "checks", "solutions"):
        base = ROOT / folder
        actual = {p.relative_to(base).as_posix() for p in base.rglob("*.py")}
        if actual != expected:
            raise ValueError(f"{folder} 与清单不一致 {sorted(actual ^ expected)}")
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(review, course.exercises))
    failed = [row for row in rows if row["issues"]]
    for row in failed:
        print(row["id"], *row["issues"], sep=" · ")
    print(f"{len(course.topics)} 个课题，{len(rows)} 道练习，异常 {len(failed)} 道")
    for key in PROBES:
        print(key, dict(Counter(row[key] for row in rows if key in row)))
    print(
        "分场景题目",
        sum(bool(row["cases"]) for row in rows),
        "场景",
        sum(row["cases"] for row in rows),
    )
    if output:
        output.write_text(
            json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    if html:
        html.write_text(
            course_report(course, rows, ROOT), encoding="utf-8", newline="\n"
        )
    return int(bool(failed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=3)
    parser.add_argument("--json", type=Path, help="可选的逐题结果文件")
    parser.add_argument("--html", type=Path, help="生成可离线检索的逐题验收报告")
    options = parser.parse_args()
    if (
        options.html
        and options.json
        and options.html.resolve() == options.json.resolve()
    ):
        parser.error("请为 HTML 和 JSON 分别指定文件。")
    raise SystemExit(audit(options.jobs, options.json, options.html))
