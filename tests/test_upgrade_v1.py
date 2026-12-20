"""v0.9.0 升级到 1.0 时只替换原题，进度与个性化内容逐字节保留。"""

from codecs import BOM_UTF8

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
