import ast
from pathlib import Path

assert is_lucky is True, "12321 反着读还是 12321，应该是幸运号"

# 只替换题目的初始输入，保留学员的辅助函数、切片或循环等实现。
_path = Path("exercises/strings/strings10.py").resolve()
_tree = ast.parse(_path.read_text(encoding="utf-8"))
for _stmt in _tree.body:
    if isinstance(_stmt, (ast.Assign, ast.AnnAssign)) and _stmt.value is not None:
        _targets = _stmt.targets if isinstance(_stmt, ast.Assign) else [_stmt.target]
        if any(isinstance(t, ast.Name) and t.id == "code" for t in _targets):
            _stmt.value = ast.copy_location(ast.Name("_sample", ast.Load()), _stmt)
            break
else:
    raise AssertionError("请保留题目中给 code 赋值的语句。")

_program = compile(_tree, str(_path), "exec")
for _sample, _expected in [("1234", False), ("1221", True), ("1231", False)]:
    _env = {"__name__": __name__, "_sample": _sample}
    exec(_program, _env)  # noqa: S102  在判题子进程内用新样例重跑同一道练习
    assert _env.get("is_lucky") is _expected, (
        f"再试试编号 {_sample}，要比较完整的正反顺序。"
    )
