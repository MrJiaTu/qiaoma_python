"""在一次命令或应用运行期间选择兼容字体的界面符号。"""

from contextvars import ContextVar

PLAIN = ContextVar("qiaoma_plain", default=False)

# Rich 按列排版。每个替代符都与原符号占用相同列数，锁保留两列。
_SIMPLE = str.maketrans(
    {
        "🔒": "锁",
        "▶": ">",
        "▸": ">",
        "✔": "+",
        "✓": "+",
        "×": "x",
        "★": "*",
        "○": "o",
        "·": ".",
        "━": "=",
        "─": "-",
        "↑": "^",
        "↓": "v",
        "←": "<",
        "→": ">",
        "↳": ">",
        "–": "-",
        "—": "-",
        **dict(zip("▁▂▃▄▅▆▇█", ".:-=+*%#")),
        **dict(zip("░▒▓", ":+%")),
    }
)


def symbols(label: str) -> str:
    """仅用于界面固定符号。不要传入用户代码、题目、路径和运行输出。"""
    return label.translate(_SIMPLE) if PLAIN.get() else label
