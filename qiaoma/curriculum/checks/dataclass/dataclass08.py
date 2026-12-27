import sys as _sys
from typing import get_args as _args, get_origin as _origin, get_type_hints as _hints

with _check_cases.case("保留原菜单"):
    assert menu == {"鱼香肉丝": 28.0, "麻婆豆腐": 18.0}, "请保留原菜单和价格。"

with _check_cases.case("菜单键值类型"):
    try:
        _annotation = _hints(_sys.modules[__name__]).get("menu")
    except (NameError, TypeError, SyntaxError) as _error:
        raise AssertionError("请检查类型名称及导入，确保注解可以解析。") from _error
    assert _origin(_annotation) is dict and _args(_annotation) == (str, float), (
        "请给 menu 本身加上字典注解，键为字符串，值为浮点数。"
    )
