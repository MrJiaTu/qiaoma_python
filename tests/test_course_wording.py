"""题面要能在终端完整显示，给出的样例要与参考实现一致。"""

import ast
import re
from runpy import run_path

import pytest
from rich.cells import cell_len

from qiaoma.core.manifest import load_manifest
from qiaoma.core.workspace import packaged_curriculum

ROOT = packaged_curriculum()
COURSE = load_manifest(ROOT)


def test_prompts_fit_80_column_editor():
    # 80 列终端减去编辑器边框、行号和滚动条，中文按实际显示宽度计。
    for exercise in COURSE.exercises:
        source = exercise.path(ROOT).read_text(encoding="utf-8")
        assert source.splitlines().count("# 我还没做完") == 1, exercise.id
        prompt = source.split("# 我还没做完", 1)[0]
        for line in prompt.splitlines():
            assert cell_len(line) <= 72, (exercise.id, line)


@pytest.mark.parametrize(
    ("exercise_id", "function"),
    [
        ("algo_stack03", "daily_temperatures"),
        ("algo_stack05", "group_anagrams"),
        ("interview_coding04", "spiral_order"),
    ],
)
def test_list_examples_match_reference(exercise_id, function):
    # 直接从题面提取文字示例，防止示例顺序和实际返回的列表顺序不一致。
    exercise = COURSE.exercise(exercise_id)
    text = exercise.path(ROOT).read_text(encoding="utf-8")
    example = re.search(r"【示例】输入 (\[.*\])，\n#\s+返回 (\[.*\])。", text)
    assert example, exercise_id
    values, expected = map(ast.literal_eval, example.groups())
    code = ROOT / "solutions" / exercise.topic / f"{exercise.id}.py"
    assert run_path(str(code))[function](values) == expected
