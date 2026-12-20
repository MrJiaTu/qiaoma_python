import ast
from pathlib import Path

assert ranking == [("大闸蟹", 500), ("月饼", 300), ("茶叶", 200)], (
    "请按销量从高到低排列商品。"
)

# 原样例中的名称升序与销量降序碰巧一致。换一组商品，执行同一段排序代码。
_path = Path("exercises/closures/closures08.py").resolve()
_tree = ast.parse(_path.read_text(encoding="utf-8-sig"))
for _stmt in _tree.body:
    if isinstance(_stmt, (ast.Assign, ast.AnnAssign)) and _stmt.value is not None:
        _targets = _stmt.targets if isinstance(_stmt, ast.Assign) else [_stmt.target]
        if any(isinstance(t, ast.Name) and t.id == "goods" for t in _targets):
            _stmt.value = ast.copy_location(ast.Name("_sample", ast.Load()), _stmt)
            break
else:
    raise AssertionError("请保留题目中给 goods 赋值的语句。")

_sample = [("月饼", 9), ("茶叶", 100), ("大闸蟹", 20), ("桂花糕", 45)]
_expected = sorted(_sample, key=lambda item: item[1], reverse=True)
_env = {"__name__": __name__, "_sample": _sample}
exec(compile(_tree, str(_path), "exec"), _env)  # noqa: S102  在判题子进程内用新样例重跑同一道练习
assert _env.get("ranking") == _expected, (
    "换一组商品后排序不对，请按销量降序而非商品名称排序。"
)
