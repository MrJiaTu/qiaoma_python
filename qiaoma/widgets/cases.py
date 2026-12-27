"""命令行和编辑器共用判题场景反馈。"""

from rich.text import Text

from ..core.display import symbols
from ..core.runner import CheckResult


def format_cases(result: CheckResult, *, width: int = 80) -> Text:
    """按完整场景换行，先展示失败项，图标和名称放在同一行。"""
    line = Text(result.case_summary, style="bold")
    used = line.cell_len
    for case in sorted(result.cases, key=lambda case: case.passed):
        icon, color = ("✓", "#53dfc2") if case.passed else ("×", "#ff8e9e")
        label = Text(f"{symbols(icon)} {' '.join(case.name.split())}", color)
        label.truncate(max(1, width), overflow="ellipsis")
        if used + 3 + label.cell_len > width:
            line.append("\n")
            used = 0
        else:
            line.append("   ")
            used += 3
        line.append_text(label)
        used += label.cell_len
    return line
