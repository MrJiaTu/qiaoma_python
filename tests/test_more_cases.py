"""入门后六个课题的反例、等价实现和隔离回归。"""

from pathlib import Path
from shutil import copyfile

import pytest

from qiaoma.core.manifest import load_manifest, reference_code
from qiaoma.core.runner import run_check
from qiaoma.core.workspace import packaged_curriculum

ROOT = packaged_curriculum()
COURSE = load_manifest(ROOT)


@pytest.fixture
def check(tmp_path):
    def submit(exercise_id, source):
        ex = COURSE.exercise(exercise_id)
        path = ex.path(tmp_path)
        target = ex.check_path(tmp_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
        copyfile(ex.check_path(ROOT), target)
        before = path.read_bytes()
        result = run_check(tmp_path, ex)
        assert not result.internal_error, result.message
        assert path.read_bytes() == before
        return result

    return submit


@pytest.mark.parametrize(
    "exercise_id,old,new",
    [
        ("dicts01", 'order["价格"] + order["配送费"]', "28"),
        ("dicts03", 'discounts.get("普通", 1.0)', "1.0"),
        ("dicts04", 'stock["可乐"] - 1', "23"),
        ("dicts06", "revenue = revenue + amount", "revenue = 200"),
        ("dicts10", 'order["收件人"]["城市"]', '"杭州"'),
        ("slicing01", "stops[:3]", "[stops[0], stops[1], stops[2]]"),
        ("slicing05", "[n ** 2 for n in range(1, 6)]", "[1, 4, 9, 16, 25]"),
        ("slicing06", "s >= 60", "s > 55"),
        ("slicing10", "cart[1:3]", "cart[1:]"),
        ("exceptions01", "int(user_input)", "0"),
        ("exceptions02", "amount > balance", "amount >= balance"),
        ("exceptions03", "sum(scores) / len(scores)", "sum(scores) // len(scores)"),
        ("exceptions04", "finally:\n    logged = True", "logged = True  # finally"),
        ("exceptions05", "return f.read()", 'return "无记录"'),
        ("exceptions06", 'config["timeout"]', 'config.get("timeout") or 30'),
        ("exceptions07", "price > balance", "price >= balance"),
        ("exceptions08", "str(e)", '"手机号必须是 11 位"'),
        ("exceptions09", "if ok:", "if attempts == 3:"),
        ("exceptions10", 'else:\n    status = "成功"', 'status = "成功"  # else'),
        ("files02", "text = f.read()", 'text = "今日特价：宫保鸡丁"'),
        ("files04", "len(f.readlines())", "3"),
        ("files06", "total = total + float(amount)", "total = 20.5"),
        ("files07", "not os.path.exists", "True or os.path.exists"),
        (
            "files08",
            'name + "\\n" for name in names',
            '["张三\\n", "李四\\n", "王五\\n"]',
        ),
        ("files09", "line.strip()", "line[:-1]"),
        ("files10", 'balance = loaded["balance"]', 'balance = wallet["balance"]'),
        ("modules02", 'Decimal("0.1") + Decimal("0.2")', 'Decimal("0.3")'),
        ("modules03", "(end - start).days", "212"),
        ("modules05", "math.ceil(items / per_box)", "items // per_box + 1"),
        ("modules06", "math.gcd(12, 18)", "6"),
        ("modules07", "statistics.mean(scores)", "85"),
        ("modules09", 'Path("data") / "report.txt"', '"data/report.txt"'),
        ("modules10", "random.sample(numbers, 2)", "numbers[:2]"),
        ("oop_basic01", "self.title = title", 'self.title = "西游记"'),
        ("oop_basic02", "self.is_borrowed = False", "self.is_borrowed = True"),
        (
            "oop_basic04",
            "self.books.append(book)",
            "self.books += [book] if book not in self.books else []",
        ),
        ("oop_basic05", "return len(self.books)", "return 3"),
        (
            "oop_basic06",
            'opening_hours = "9:00-21:00"',
            'def __init__(self):\n        self.opening_hours = "9:00-21:00"\n    opening_hours = "9:00-21:00"',
        ),
        ("oop_basic07", "self.fmt = fmt", 'self.fmt = "epub"'),
        ("oop_basic08", "self.downloaded = False", "self.downloaded = True"),
        ("oop_basic09", "isinstance(item, Book)", "type(item) == Book"),
        ("oop_basic10", "return days * 0.5", "return 1.5"),
    ],
)
def test_example_alone_does_not_pass(check, exercise_id, old, new):
    source = reference_code(COURSE.exercise(exercise_id))
    assert old in source
    result = check(exercise_id, source.replace(old, new))
    assert result.status == "failed" and result.cases, result.message
    assert result.cases[0].passed
    assert any(not c.passed for c in result.cases[1:])
    assert "checks/" not in result.message and "Traceback" not in result.message


@pytest.mark.parametrize(
    "exercise_id,source",
    [
        ("dicts04", 'stock: dict = {"可乐": 24, "雪碧": 18}\nstock["可乐"] -= 1'),
        (
            "dicts05",
            'menu={"鱼香肉丝":28,"麻婆豆腐":18,"宫保鸡丁":32}\ndish_names = list(menu)',
        ),
        ("slicing05", "areas = [x*x for x in range(1, 6)]"),
        (
            "exceptions08",
            'def validate(phone): raise ValueError("手机号必须是 11 位")\nerror=None\ntry: validate("13800")\nexcept ValueError as err: error=err.args[0]',
        ),
        (
            "files02",
            'from pathlib import Path\np=Path("menu.txt")\np.write_text("今日特价：宫保鸡丁", encoding="utf-8")\ntext=p.read_text(encoding="utf-8")',
        ),
        (
            "files04",
            'with open("checkin.txt","w",encoding="utf-8") as output:\n    output.writelines(["张三\\n", "李四\\n", "王五\\n"])\nwith open("checkin.txt",encoding="utf-8") as source:\n    count = sum(1 for _ in source)',
        ),
        (
            "files07",
            'from pathlib import Path\nstatus = "已建档" if Path("health档案.txt").is_file() else "待建档"',
        ),
        (
            "modules03",
            "import datetime as dt\nstart, end = dt.date(2026,2,1), dt.date(2026,9,1)\ndays = (end-start).days",
        ),
        ("modules06", "from math import gcd as common\nshare = common(18, 12)"),
        (
            "modules09",
            'import pathlib as p\nreport = p.Path("data", "report.txt").as_posix()',
        ),
        (
            "modules10",
            "from random import sample as pick\nnumbers = ['A001','A002','A003','A004','A005']\nwinners = sorted(pick(numbers, k=2))",
        ),
        (
            "oop_basic09",
            "class Book: pass\nclass Magazine: pass\nitem: Book = Book()\nis_book = isinstance(item, Book)",
        ),
    ],
)
def test_equivalent_implementation(check, exercise_id, source):
    result = check(exercise_id, source)
    assert result.passed and len(result.cases) >= 2, result.message
    assert all(case.passed for case in result.cases)


def test_failures_keep_the_learner_line_and_other_cases_run(check):
    source = reference_code(COURSE.exercise("slicing01"))
    result = check("slicing01", source + "\nif len(stops) == 2: 1 / 0")
    assert not result.passed and "第 3 行" in result.message
    assert "ZeroDivisionError" in result.message
    assert [case.passed for case in result.cases] == [True, False, True]


def test_case_replays_never_touch_existing_wallet(check, tmp_path: Path):
    wallet = tmp_path / "wallet.json"
    wallet.write_bytes(b"private data")
    result = check("files10", reference_code(COURSE.exercise("files10")))
    assert result.passed and len(result.cases) == 3
    assert wallet.read_bytes() == b"private data"


def test_path_open_accepts_multiple_writes_across_python_versions(check):
    answer = """from pathlib import Path
menu = Path("menu.txt")
with menu.open("w", encoding="utf-8") as out:
    out.write("今日特价：")
    out.write("宫保鸡丁")
text = menu.read_text(encoding="utf-8")
"""
    result = check("files02", answer)
    assert result.passed and result.case_summary == "通过 3/3 项", result.message
