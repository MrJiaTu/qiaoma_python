"""判题运行器：在子进程中执行「题目代码 + 隐藏检查」。

题目文件中若仍存在「我还没做完」标记，判为 blocked；
否则在同一命名空间先后执行题目与检查，断言全部通过为 passed。
"""

from __future__ import annotations

import ast
import json
import math
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .manifest import Exercise

NOT_DONE_MARKER = "我还没做完"
_RESULT_PREFIX = "\nQIAOMA_RESULT:"


def has_not_done_marker(source: str) -> bool:
    """标记必须是形如 ``# 我还没做完`` 的注释行，题面注释中提到不算。"""
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") and NOT_DONE_MARKER in stripped:
            return True
    return False


@dataclass(frozen=True)
class CaseResult:
    """界面只展示场景名称和成败，不返回检查代码或隐藏答案。"""

    name: str
    passed: bool


@dataclass(frozen=True)
class CheckResult:
    """判题结果。status: passed / failed / blocked。"""

    status: str
    message: str
    internal_error: bool = False
    cases: tuple[CaseResult, ...] = ()

    @property
    def case_summary(self) -> str:
        if not self.cases:
            return ""
        count = sum(case.passed for case in self.cases)
        return f"通过 {count}/{len(self.cases)} 项"

    @property
    def passed(self) -> bool:
        return self.status == "passed"

    @property
    def counts_as_attempt(self) -> bool:
        return self.status in {"passed", "failed"} and not self.internal_error


_TIPS = {
    IndentationError: "检查缩进。每层用 4 个空格，同一层的代码左侧要对齐。",
    SyntaxError: "检查这一行和上一行的括号、引号是否成对，行尾是否缺少冒号。",
    NameError: "核对变量名、函数名的拼写和大小写，先定义再使用。",
    TypeError: "检查运算两边的类型，以及函数参数的个数和类型。",
    ValueError: "检查传入的值是否符合要求，尤其是字符串转数字时的格式。",
    ZeroDivisionError: "除数不能为零。在做除法或取余前先判断除数。",
    IndexError: "检查下标。长度为 n 的序列，非负下标从 0 到 n-1。",
    KeyError: "字典里没有这个键。检查键名，或先用 in 判断它是否存在。",
    AttributeError: "检查对象的类型和属性名，确认该对象有这个属性或方法。",
    RecursionError: "检查递归的停止条件，每次调用都要更接近它。",
    SystemExit: "程序提前退出了。去掉 exit()，让检查能继续执行。",
}


def _feedback(error: BaseException, exercise_path: str) -> str:
    """定位最内层的学员代码，不展示检查文件的源码、行号或调用栈。"""
    line = None
    tb = error.__traceback__
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == exercise_path:
            line = tb.tb_lineno
        tb = tb.tb_next
    if isinstance(error, SyntaxError) and error.filename == exercise_path:
        line = error.lineno

    where = f"第 {line} 行 · " if line else ""
    detail = error.msg if isinstance(error, SyntaxError) else str(error)
    detail = " ".join(detail.split())
    if len(detail) > 160:
        detail = detail[:160] + "…"
    if isinstance(error, AssertionError):
        advice = detail or "结果与题目要求不符，试着用题目示例核对返回值和边界条件。"
        return f"{where}检查未通过：{advice}"

    message = f"{where}{type(error).__name__}"
    if detail:
        message += f"：{detail}"
    for kind, tip in _TIPS.items():
        if isinstance(error, kind):
            return f"{message}\n{tip}"
    return f"{message}\n对照题目要求，检查出错时的输入和变量值。"


def _replay(source: str, path: str, inputs: dict[str, Any]) -> dict[str, Any]:
    """仅在题面输入的首次顶层绑定后换值，后续计算和原始行号不变。"""
    tree = ast.parse(source, path)
    body = []
    pending = set(inputs)
    env = {"__name__": "__qiaoma__"}
    for stmt in tree.body:
        body.append(stmt)
        if isinstance(stmt, ast.FunctionDef):
            names = {stmt.name}
        elif isinstance(stmt, (ast.Assign, ast.AnnAssign)) and stmt.value is not None:
            targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
            # 同时支持 a, b = ... 以及带类型注解的赋值。
            names = {
                node.id
                for target in targets
                for node in ast.walk(target)
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)
            }
        else:
            continue
        for name in sorted(names & pending):
            key = f"__qiaoma_input_{name}"
            env[key] = inputs[name]
            override = ast.Assign(
                [ast.Name(name, ast.Store())], ast.Name(key, ast.Load())
            )
            body.append(ast.copy_location(override, stmt))
            pending.remove(name)
    if pending:
        raise AssertionError(f"请保留题目中 {', '.join(sorted(pending))} 的初始定义。")
    tree.body = body
    code = compile(ast.fix_missing_locations(tree), path, "exec", dont_inherit=True)
    exec(code, env)  # noqa: S102  所有用例共享原判题子进程和超时上限
    return env


def _matches(value: Any, expected: Any, tolerance: float) -> bool:
    if isinstance(expected, bool):
        return value is expected
    if isinstance(expected, (int, float)):
        # bool 是 int 的子类，但 True 不应通过「人数为 1」之类的检查。
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isclose(value, expected, abs_tol=tolerance, rel_tol=0)
        )
    return value == expected


class _CaseChecks:
    """供新版检查文件显式调用。旧版 assert 检查仍在原命名空间执行。"""

    def __init__(self, path: str, source: str, original: dict[str, Any]):
        self.path = path
        self.source = source
        self.original = original
        self.cases: list[CaseResult] = []
        self.failure = ""

    def _evaluate(
        self,
        output: str | tuple[str, ...],
        inputs: dict | tuple | None,
        function: str,
    ) -> Any:
        if isinstance(inputs, tuple):
            env = _replay(self.source, self.path, {})
            if not callable(env.get(function)):
                raise TypeError(f"请保留函数 {function} 的定义。")
            return env[function](*inputs)

        env = (
            self.original if inputs is None else _replay(self.source, self.path, inputs)
        )
        keys = (output,) if isinstance(output, str) else output
        for key in keys:
            if key not in env:
                raise AssertionError(f"找不到 {key}，请检查结果变量名。")
        return (
            env[output] if isinstance(output, str) else tuple(env[key] for key in keys)
        )

    def __call__(
        self,
        output: str | tuple[str, ...],
        samples: list[tuple[str, dict | tuple | None, Any]],
        hint: str,
        *,
        function: str = "",
        required_type: type | None = None,
        tolerance: float = 1e-9,
    ) -> None:
        """每行是「场景、输入、期望」。None 检查原例，字典替换输入，元组调用函数。"""
        for name, inputs, expected in samples:
            try:
                value = self._evaluate(output, inputs, function)
                if required_type and type(value) is not required_type:
                    raise AssertionError(
                        f"{output} 的类型应为 {required_type.__name__}。"
                    )
                if not _matches(value, expected, tolerance):
                    raise AssertionError(hint)
            except (Exception, SystemExit, KeyboardInterrupt) as error:  # noqa: BLE001
                self.cases.append(CaseResult(name, False))
                if not self.failure:
                    self.failure = f"{name} · {_feedback(error, self.path)}"
            else:
                self.cases.append(CaseResult(name, True))


def _execute(exercise_path: str, check_path: str) -> CheckResult:
    """只在隔离的子进程里运行，学员代码和检查共享命名空间。"""
    namespace: dict[str, Any] = {"__name__": "__qiaoma__"}
    for path in (exercise_path, check_path):
        try:
            source = Path(path).read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            return CheckResult(
                "failed", "判题出错：无法读取题目或检查文件。", internal_error=True
            )
        try:
            # 不让运行器的 future annotations 改变学员代码（例如 dataclass）的语义。
            code = compile(source, path, "exec", dont_inherit=True)
        except SyntaxError as error:
            if path == check_path:
                return CheckResult(
                    "failed", "判题出错：无法解析检查文件。", internal_error=True
                )
            return CheckResult("failed", _feedback(error, exercise_path))
        try:
            # 判题需要在同一子进程中依次运行本地练习和检查。只使用可信工作区。
            exec(code, namespace)  # noqa: S102
        # 学员代码可以抛出自定义异常，统一转成判题反馈。
        except (Exception, SystemExit, KeyboardInterrupt) as error:  # noqa: BLE001
            return CheckResult("failed", _feedback(error, exercise_path))
        if path == exercise_path:
            checks = _CaseChecks(exercise_path, source, namespace)
            namespace["_check_cases"] = checks
    if checks.failure:
        return CheckResult("failed", checks.failure, cases=tuple(checks.cases))
    return CheckResult("passed", "全部检查通过！", cases=tuple(checks.cases))


def run_check(
    workspace: Path,
    exercise: Exercise,
    timeout: float = 10.0,
) -> CheckResult:
    """运行一道题的隐藏检查，永不抛异常，统一返回 CheckResult。"""
    try:
        return _run_check(workspace, exercise, timeout)
    except Exception as error:  # noqa: BLE001  判题入口统一返回内部错误
        return CheckResult("failed", f"判题出错：{error}", internal_error=True)


def _run_check(
    workspace: Path,
    exercise: Exercise,
    timeout: float,
) -> CheckResult:
    workspace = workspace.resolve()
    source = exercise.path(workspace).read_text(encoding="utf-8")
    if has_not_done_marker(source):
        return CheckResult(
            "blocked",
            "这道题还带着「我还没做完」标记：先修复代码，再删除标记所在行。",
        )

    try:
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-X",
                "utf8",  # 强制 UTF-8 模式：中文报错信息在 Windows 下不被 GBK 弄花
                __file__,
                str(exercise.path(workspace)),
                str(exercise.check_path(workspace)),
            ],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            cwd=str(workspace),
        )
    except subprocess.TimeoutExpired:
        return CheckResult(
            "failed",
            f"执行超时（超过 {timeout:g} 秒），请检查循环能否结束，递归是否有停止条件。",
        )

    # 学员代码可能直接退出；退出码为 0 也必须收到完整判题结果才能算通过。
    _, marker, payload = proc.stderr.rpartition(_RESULT_PREFIX)
    if proc.returncode or not marker:
        return CheckResult(
            "failed", "程序提前退出，检查未完成。请移除提前退出程序的语句。"
        )
    data = json.loads(payload.splitlines()[0])
    data["cases"] = tuple(CaseResult(**case) for case in data.get("cases", []))
    return CheckResult(**data)


if __name__ == "__main__":
    result = _execute(sys.argv[1], sys.argv[2])
    print(_RESULT_PREFIX + json.dumps(asdict(result)), file=sys.__stderr__)
