"""可更换输入的判题场景，覆盖等价实现、反馈、旧工作区和无副作用重跑。"""

from shutil import copyfile

import pytest

from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import CaseResult, run_check
from qiaoma.core.workspace import packaged_curriculum

ROOT = packaged_curriculum()
COURSE = load_manifest(ROOT)
CARD = "card_money = 50\nnoodle_price = 12.5\n"


@pytest.fixture
def check(tmp_path):
    def submit(exercise_id, source, custom_check=None):
        exercise = COURSE.exercise(exercise_id)
        path = exercise.path(tmp_path)
        check_path = exercise.check_path(tmp_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        check_path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
        if custom_check is None:
            copyfile(exercise.check_path(ROOT), check_path)
        else:
            check_path.write_text(custom_check, encoding="utf-8")
        original = path.read_bytes()
        result = run_check(tmp_path, exercise)
        assert not result.internal_error, result.message
        assert path.read_bytes() == original
        return result

    return submit


def test_hardcoded_card_reports_each_case_and_one_hint(check):
    result = check("variables01", CARD + "balance = 37.5")
    assert result.status == "failed" and result.counts_as_attempt
    assert result.case_summary == "通过 1/4 项"
    assert result.cases == (
        CaseResult("普通消费", True),
        CaseResult("不同余额", False),
        CaseResult("刚好用完", False),
        CaseResult("小数金额", False),
    )
    assert "不同余额" in result.message and "card_money" in result.message
    assert "62.5" not in result.message


def test_replay_retains_line_number_and_continues_after_an_error(check):
    source = CARD + "balance = card_money - noodle_price\nif balance == 0: 1 / 0"
    result = check("variables01", source)
    assert result.case_summary == "通过 3/4 项" and not result.passed
    assert "刚好用完" in result.message and "第 4 行" in result.message
    assert "ZeroDivisionError" in result.message and "Traceback" not in result.message
    assert result.cases[-1].passed


@pytest.mark.parametrize(
    "exercise_id,source",
    [
        ("variables01", "balance = 37.5"),
        ("variables06", "hour = 11\nis_open = 10 <= hour <= 19"),
        ("conditions03", "year = 2024\nis_leap = year % 4 == 0"),
        ("strings09", 'filename = "毕业照.jpg"\nis_photo = ".jpg" in filename'),
        ("loops03", "scores = [78,55,92,60,43,88]\npassed = 4"),
        (
            "lists04",
            "scores = [82,95,78,90]\nranking = sorted(set(scores), reverse=True)",
        ),
        ("functions03", "def split_bill(a, b): return 62.5\neach = split_bill(250, 4)"),
        ("functions07", "order_count = 0\ndef receive_order(): pass\norder_count += 2"),
    ],
)
def test_passing_only_the_example_fails(check, exercise_id, source):
    result = check(exercise_id, source)
    assert result.status == "failed" and "检查未通过" in result.message


@pytest.mark.parametrize(
    "exercise_id,source",
    [
        (
            "variables01",
            (
                "card_money, noodle_price = 50, 12.5\n"
                "def pay(cost): return card_money - cost\nbalance = pay(noodle_price)"
            ),
        ),
        (
            "variables01",
            (
                "card_money: float\ncard_money = 50\nnoodle_price: float = 12.5\n"
                "balance = round(card_money - noodle_price, 2)"
            ),
        ),
        (
            "variables07",
            'mine, his = "豆浆", "油条"\ntmp = mine\nmine = his\nhis = tmp',
        ),
        ("strings06", 'names = ["张三", "李四", "王五"]\ntext = "、".join(names)'),
        ("lists04", "scores = [82, 95, 78, 90]\nscores.sort()\nranking = scores[::-1]"),
        ("functions03", "split_bill = lambda a, b: a / b\neach = split_bill(250, 4)"),
    ],
)
def test_different_implementations_pass(check, exercise_id, source):
    result = check(exercise_id, source)
    assert result.passed and len(result.cases) >= 2, result.message
    assert all(case.passed for case in result.cases)


@pytest.mark.parametrize(
    "order,valid",
    [
        ('"黄焖鸡x1 备注:微辣"', False),
        ('place_order("黄焖鸡", 1, "微辣")', False),
        ('place_order(note="微辣", dish="黄焖鸡")', True),
        ('place_order("黄焖鸡", **{"note":"微辣"})', True),
    ],
)
def test_order_must_follow_the_default_count(check, order, valid):
    source = reference_code(COURSE.exercise("functions05")).split("order = ")[0]
    result = check("functions05", source + "order = " + order)
    assert result.passed is valid
    assert result.cases[1] == CaseResult("默认份数变化", valid)
    if not valid:
        assert "note" in result.message and "count" in result.message


def test_old_and_custom_checks_do_not_opt_in_by_exercise_id(check):
    result = check("variables01", "balance = 37.5", "assert balance == 37.5")
    assert result.passed and result.cases == () and result.case_summary == ""
    blocked = check("variables01", "# 我还没做完\nbalance = 37.5")
    assert blocked.status == "blocked" and not blocked.cases
