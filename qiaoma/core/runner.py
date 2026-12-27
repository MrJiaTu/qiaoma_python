"""判题运行器：在子进程中执行「题目代码 + 隐藏检查」。

题目文件中若仍存在「我还没做完」标记，判为 blocked；
否则在同一命名空间先后执行题目与检查，断言全部通过为 passed。
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .manifest import Exercise

NOT_DONE_MARKER = "我还没做完"
_RESULT_PREFIX = "\nQIAOMA_RESULT:"


def has_not_done_marker(source: str) -> bool:
    """标记必须是形如 ``# 我还没做完`` 的注释行，题面注释中提到不算。"""
    if NOT_DONE_MARKER not in source:
        return False
    import tokenize
    from io import StringIO

    # 粘贴的草稿也可能带有 BOM 或使用旧式回车换行，与文件读取保持一致。
    source = source.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    rows = {
        number
        for number, line in enumerate(source.split("\n"), 1)
        if line.lstrip().startswith("#")
        and line.lstrip()[1:].strip() == NOT_DONE_MARKER
    }
    if not rows:
        return False
    try:
        return any(
            token.type == tokenize.COMMENT and token.start[0] in rows
            for token in tokenize.generate_tokens(StringIO(source).readline)
        )
    except (tokenize.TokenError, SyntaxError):
        # 代码还在输入，语法暂不完整时仍保留原有的防误运行行为。
        return True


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


def _replay(
    source: str | ast.Module, path: str, inputs: dict[str, Any]
) -> dict[str, Any]:
    """仅在题面输入的首次顶层绑定后换值，后续计算和原始行号不变。"""
    tree = ast.parse(source, path) if isinstance(source, str) else source
    body = []
    pending = set(inputs)
    env = {"__name__": "__qiaoma__"}
    for stmt in tree.body:
        body.append(stmt)
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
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
    if isinstance(expected, (list, tuple)):
        return (
            isinstance(value, type(expected))
            and len(value) == len(expected)
            and all(
                _matches(item, target, tolerance)
                for item, target in zip(value, expected)
            )
        )
    if isinstance(expected, dict):
        return (
            isinstance(value, dict)
            and value.keys() == expected.keys()
            and all(
                _matches(value[key], target, tolerance)
                for key, target in expected.items()
            )
        )
    if isinstance(expected, bool):
        return value is expected
    if isinstance(expected, (int, float)):
        # bool 是 int 的子类，但 True 不应通过「人数为 1」之类的检查。
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        if isinstance(expected, int) and isinstance(value, int):
            return value == expected
        return abs(value - expected) <= tolerance
    return value == expected


class _CaseChecks:
    """供新版检查文件显式调用。旧版 assert 检查仍在原命名空间执行。"""

    def __init__(self, path: str, source: str, original: dict[str, Any]):
        self.path = path
        self.source = source
        self.original = original
        self.cases: list[CaseResult] = []
        self.failure = ""

    @contextmanager
    def case(self, name: str) -> Iterator[None]:
        """自定义场景可检查状态变化、文件或异常。单项失败不影响其他场景。"""
        try:
            yield
        except (Exception, SystemExit, KeyboardInterrupt) as error:  # noqa: BLE001
            self.cases.append(CaseResult(name, False))
            if not self.failure:
                self.failure = f"{name} · {_feedback(error, self.path)}"
        else:
            self.cases.append(CaseResult(name, True))

    def tree(self) -> ast.Module:
        """创建独立的题面语法树，供检查替换没有预设变量的固定示例。"""
        return ast.parse(self.source, self.path)

    def replay(
        self, inputs: dict[str, Any] | None = None, *, tree: ast.Module | None = None
    ) -> dict[str, Any]:
        """在新命名空间重跑单个变体，不改写学员源文件。"""
        return _replay(
            tree if tree is not None else self.source, self.path, inputs or {}
        )

    def replay_file(self, filename: str, content: str) -> dict[str, Any]:
        """只替换文件题的示例写入，原程序仍需自行读取和处理文件。"""
        from unittest.mock import patch

        original = open
        target = Path(filename).resolve()

        def open_sample(file, mode="r", *args, **kwargs):
            stream = original(file, mode, *args, **kwargs)
            if (
                "w" in mode
                and "b" not in mode
                and not isinstance(file, int)
                and Path(file).resolve() == target
            ):
                # 兼容多次 write、writelines 以及 pathlib.Path.write_text。
                # 写入真实文件，让 seek、迭代和正常读回保持原有语义。
                stream.write(content)
                stream.write = len
                stream.writelines = lambda lines: None
            return stream

        # Python 3.10 的 Path.open 使用预先绑定的打开函数，替换 io.open 不会影响它。
        # 直接拦截三个公开入口，避免依赖各版本 pathlib 的内部实现。
        with (
            patch("builtins.open", open_sample),
            patch("io.open", open_sample),
            patch.object(Path, "open", open_sample),
        ):
            return self.replay()

    def replay_clock(self, duration: float) -> dict[str, Any]:
        """把题面里的 sleep 变为可控的虚拟时间，避免依赖操作系统的调度精度。"""
        import time
        from contextlib import ExitStack
        from unittest.mock import patch

        now = 10.0

        def advance(seconds):
            nonlocal now
            now += duration

        with ExitStack() as stack:
            stack.enter_context(patch.object(time, "sleep", advance))
            for name in ("time", "monotonic", "perf_counter"):
                stack.enter_context(patch.object(time, name, lambda: now))
                stack.enter_context(
                    patch.object(time, name + "_ns", lambda: round(now * 1e9))
                )
            return self.replay()

    def replay_threads(self, count: int) -> dict[str, Any]:
        """模拟慢任务。首次限时 join 尚未完成，继续等待才交付结果。"""
        from threading import Thread, current_thread, main_thread
        from unittest.mock import patch

        started = set()
        timed_out = set()
        finished = set()
        polls: dict = {}

        def start(thread):
            assert thread not in started, "每个线程只能启动一次。"
            started.add(thread)

        def join(thread, timeout=None):
            assert current_thread() is main_thread(), "请在主线程中等待。"
            assert thread in started, "先启动线程，再等待它完成。"
            if thread in finished:
                return
            if timeout is not None and thread not in timed_out:
                timed_out.add(thread)
                return
            thread.run()
            finished.add(thread)

        def is_alive(thread):
            polls[thread] = polls.get(thread, 0) + 1
            assert polls[thread] <= 100, "不要空转轮询线程，请使用 join 等待任务完成。"
            return thread in started and thread not in finished

        with (
            patch.object(Thread, "start", start),
            patch.object(Thread, "join", join),
            patch.object(Thread, "is_alive", is_alive),
        ):
            trial = self.replay()
        assert len(started) == count and started == finished, (
            "请逐个 join，等待所有工作线程完成。限时等待返回时，任务可能仍在运行。"
        )
        return trial

    def _evaluate(
        self,
        output: str | tuple[str, ...],
        inputs: dict | tuple | None,
        function: str,
    ) -> Any:
        if isinstance(inputs, tuple):
            env = self.replay()
            if not callable(env.get(function)):
                raise TypeError(f"请保留函数 {function} 的定义。")
            return env[function](*inputs)

        env = self.original if inputs is None else self.replay(inputs)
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
            with self.case(name):
                value = self._evaluate(output, inputs, function)
                if required_type and type(value) is not required_type:
                    raise AssertionError(
                        f"{output} 的类型应为 {required_type.__name__}。"
                    )
                if not _matches(value, expected, tolerance):
                    raise AssertionError(hint)


def _check_linear(function, args: tuple, advice: str):
    """在代表性长输入上统计学员代码执行行数，避免按源码中的循环关键字判分。"""
    filename = function.__code__.co_filename
    remaining = 32 * len(args[0])

    def count_lines(frame, event, arg):
        nonlocal remaining
        if frame.f_code.co_filename != filename:
            return None
        if event == "line":
            remaining -= 1
            if remaining < 0:
                raise AssertionError(advice)
        return count_lines

    previous = sys.gettrace()
    sys.settrace(count_lines)
    try:
        return function(*args)
    finally:
        sys.settrace(previous)


def _execute(exercise_path: str, check_path: str) -> CheckResult:
    """只在隔离的子进程里运行，学员代码和检查共享命名空间。"""
    # 为 dataclass 和推迟求值的类型注解提供与普通模块一致的命名空间。
    module = ModuleType("__qiaoma__")
    sys.modules[module.__name__] = module
    namespace = vars(module)
    programs = {}
    # 先校验检查文件，防止空文件直接判通过或坏检查导致错误打卡。
    for path in (check_path, exercise_path):
        try:
            source = Path(path).read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            name = "题目" if path == exercise_path else "检查"
            return CheckResult(
                "failed",
                f"无法读取{name}文件，请保存为 UTF-8 后重试。",
                internal_error=True,
            )
        except OSError:
            return CheckResult(
                "failed", "判题出错：无法读取题目或检查文件。", internal_error=True
            )
        try:
            if path == check_path and not any(
                not (
                    isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                )
                and not isinstance(node, ast.Pass)
                for node in ast.parse(source, path).body
            ):
                return CheckResult(
                    "failed", "判题出错：检查文件没有有效检查。", internal_error=True
                )
            # 不让运行器的 future annotations 改变学员代码（例如 dataclass）的语义。
            programs[path] = compile(source, path, "exec", dont_inherit=True)
            if path == exercise_path:
                answer = source
        except SyntaxError as error:
            if path == check_path:
                return CheckResult(
                    "failed", "判题出错：无法解析检查文件。", internal_error=True
                )
            return CheckResult("failed", _feedback(error, exercise_path))
    for path in (exercise_path, check_path):
        try:
            # 判题需要在同一子进程中依次运行本地练习和检查。只使用可信工作区。
            exec(programs[path], namespace)  # noqa: S102
        # 学员代码可以抛出自定义异常，统一转成判题反馈。
        except (Exception, SystemExit, KeyboardInterrupt) as error:  # noqa: BLE001
            return CheckResult("failed", _feedback(error, exercise_path))
        if path == exercise_path:
            checks = _CaseChecks(exercise_path, answer, namespace)
            namespace["_check_cases"] = checks
            namespace["_check_linear"] = _check_linear
    if checks.failure:
        return CheckResult("failed", checks.failure, cases=tuple(checks.cases))
    return CheckResult("passed", "全部检查通过！", cases=tuple(checks.cases))


def run_check(
    workspace: Path,
    exercise: Exercise,
    timeout: float = 10.0,
    *,
    draft: str | None = None,
) -> CheckResult:
    """检查工作区练习或独立复习草稿。文件与启动异常均不计入学习记录。"""
    try:
        return _run_check(workspace, exercise, timeout, draft)
    except UnicodeDecodeError:
        return CheckResult(
            "failed", "无法读取题目文件，请保存为 UTF-8 后重试。", internal_error=True
        )
    except Exception as error:  # noqa: BLE001  判题入口统一返回内部错误
        return CheckResult("failed", f"判题出错：{error}", internal_error=True)


def _run_check(
    workspace: Path,
    exercise: Exercise,
    timeout: float,
    draft: str | None,
) -> CheckResult:
    from .manifest import has_reference

    workspace = workspace.resolve()
    source = (
        draft
        if draft is not None
        else exercise.path(workspace).read_text(encoding="utf-8-sig")
    )
    if has_not_done_marker(source):
        return CheckResult(
            "blocked",
            "这道题还带着「我还没做完」标记：先修复代码，再删除标记所在行。",
        )

    # 这些题的样例会读写固定名称的文件，甚至清理整个 tmp_build 目录。
    # 仅给内置题切换工作目录，自定义课程仍可访问自己的相对路径数据。
    uses_files = exercise.topic == "files" or exercise.id in {
        "exceptions05",
        "generators08",
        "context05",
        "context07",
    }
    if draft is None and (not uses_files or not has_reference(exercise)):
        return _run_child(workspace, exercise, timeout)

    from shutil import copyfile
    from tempfile import TemporaryDirectory

    from .workspace import portable_name

    if not all(map(portable_name, (exercise.topic, exercise.id))):
        return CheckResult("failed", "练习编号无效。", internal_error=True)

    # 检查脚本可能相对 cwd 再次访问题面，保留两个文件在工作区的原始布局。
    with TemporaryDirectory(prefix="qiaoma-check-") as folder:
        root = Path(folder)
        target = exercise.path(root)
        check = exercise.check_path(root)
        target.parent.mkdir(parents=True)
        check.parent.mkdir(parents=True)
        # 避免 Windows 再次转换 CRLF，导致错误位置多算空行。
        target.write_bytes(source.encode("utf-8"))
        copyfile(exercise.check_path(workspace), check)
        return _run_child(root, exercise, timeout)


def _run_child(workspace: Path, exercise: Exercise, timeout: float) -> CheckResult:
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
            stdin=subprocess.DEVNULL,  # 自动检查不能抢走编辑器的键盘输入。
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
    # 练习中的日志与警告不进入判题协议，避免循环打印占满父进程内存。
    with open(os.devnull, "w", encoding="utf-8") as sink:
        sys.stderr = sink
        result = _execute(sys.argv[1], sys.argv[2])
        sys.stderr = sys.__stderr__
    print(_RESULT_PREFIX + json.dumps(asdict(result)), file=sys.__stderr__)
