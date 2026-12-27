"""v0.9.0 升级到 1.0 时只替换原题，进度与个性化内容逐字节保留。"""

from codecs import BOM_UTF8

import pytest

from qiaoma.core import upgrade
from qiaoma.core.upgrade import update_course
from qiaoma.core.workspace import init_workspace, packaged_curriculum

OLD_FIRST = """\
# ============================================================
# 变量与类型 01 · 食堂饭卡找零
# ============================================================
# 【场景】中午你在食堂刷饭卡买了一碗 12.5 元的牛肉面，
#         饭卡里原来有 50 元。
# 【任务】修复下面的代码，让 balance 算出刷卡后的正确余额。
# 【完成】修好后删除文件里的未完成标记行，检查会自动重跑。
# ============================================================

# 我还没做完
card_money = 50
noodle_price = 12.5
balance = card_money + noodle_price  # 咦，刷个卡余额怎么还变多了？
"""


def test_upgrade_old_template_and_preserve_user_edits(tmp_path):
    ws = init_workspace(tmp_path / "旧课 程")
    info = ws / "info.toml"
    info.write_bytes(BOM_UTF8 + info.read_bytes())
    state = ws / "state.json"
    state.write_bytes(b'{"completed":["variables02"]}')
    first = ws / "exercises/variables/variables01.py"
    first.write_bytes(OLD_FIRST.replace("\n", "\r\n").encode())
    edited = ws / "exercises/variables/variables02.py"
    edited.write_bytes(b"# my answer")
    check = ws / "checks/dicts/dicts01.py"
    check.write_bytes(b"# my check")
    keep = {f: f.read_bytes() for f in (info, state, edited, check)}
    assert update_course(ws) == (0, 1)
    assert (
        first.read_bytes()
        == (packaged_curriculum() / first.relative_to(ws)).read_bytes()
    )
    assert update_course(ws) == (0, 0)
    for f, data in keep.items():
        assert f.read_bytes() == data
    # 带字节序标记的练习也可能来自学员编辑器，保守跳过。
    first.write_bytes(BOM_UTF8 + OLD_FIRST.encode())
    assert update_course(ws) == (0, 0)
    assert first.read_bytes() == BOM_UTF8 + OLD_FIRST.encode()


def test_upgrade_preserves_answer_edited_after_fingerprint_check(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    path = root / "exercises/variables/variables01.py"
    path.parent.mkdir(parents=True)
    path.write_bytes(OLD_FIRST.encode("utf-8"))
    replace = upgrade._replace

    def late_edit(target, data, *, expected):
        target.write_bytes(b"# latest answer")
        replace(target, data, expected=expected)

    monkeypatch.setattr(upgrade, "_replace", late_edit)
    with pytest.raises(OSError, match="升级期间"):
        upgrade._refresh_course_files(root)
    assert path.read_bytes() == b"# latest answer"
    assert list(path.parent.iterdir()) == [path]


def test_upgrade_dev0_checks_once_and_keep_student_edits(tmp_path):
    """前一次预览的判题与稳定版不同，用户修改或添加 BOM 后仍须保留。"""
    workspace = init_workspace(tmp_path / "预览版")
    name = "checks/closures/closures03.py"
    path = workspace / name
    original = (
        (
            'assert t1 == "T1" and ticket() == "T2", f"编号要递增：{t1}"\n\n'
            "_other = make_ticket()\n"
            'assert (_other(), ticket(), _other()) == ("T1", "T3", "T2"), '
            '"每个编号器都应从 1 开始、独立递增。"\n'
        )
        .replace("\n", "\r\n")
        .encode()
    )
    state = workspace / "state.json"
    history = b'{"completed":["closures03"],"extension":123}'
    state.write_bytes(history)
    for edited in (original + b"# private", BOM_UTF8 + original):
        path.write_bytes(edited)
        assert update_course(workspace) == (0, 0)
        assert path.read_bytes() == edited
    path.write_bytes(original)
    assert update_course(workspace) == (0, 1)
    assert path.read_bytes() == (packaged_curriculum() / name).read_bytes()
    assert update_course(workspace) == (0, 0)
    assert state.read_bytes() == history
