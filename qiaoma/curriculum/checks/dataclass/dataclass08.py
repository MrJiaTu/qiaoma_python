from types import ModuleType
from typing import get_args, get_origin, get_type_hints

assert menu == {"鱼香肉丝": 28.0, "麻婆豆腐": 18.0}, "请保留原菜单和价格。"

# 判题器用独立字典执行题目。还原模块上下文，以便解析别名和延迟注解。
_module = ModuleType(__name__)
_module.__dict__.update(globals())
_annotation = get_type_hints(_module).get("menu")
assert get_origin(_annotation) is dict and get_args(_annotation) == (str, float), (
    "请给 menu 本身标注类型，键是菜名字符串，值是浮点数价格。"
)
