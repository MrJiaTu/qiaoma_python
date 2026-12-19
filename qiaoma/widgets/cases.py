"""命令行和编辑器共用判题场景反馈。"""

from rich.text import Text

from ..core.runner import CheckResult


def format_cases(result: CheckResult) -> Text:
    line = Text(result.case_summary, style="bold")
    for case in result.cases:
        icon, color = ("✓", "#53dfc2") if case.passed else ("×", "#ff8e9e")
        line.append(f"   {icon} {case.name}", color)
    return line
