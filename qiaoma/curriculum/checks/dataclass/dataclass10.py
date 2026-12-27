from dataclasses import dataclass as _dataclass

with _check_cases.case("导出字段"):
    assert payload == {"dish": "酸辣粉", "price": 12.0}, "请导出完整的菜名和价格。"

with _check_cases.case("新增字段"):
    @_dataclass
    class _NewOrder:
        dish: str
        price: float
        paid: bool

    _data = _check_cases.replay({"order": _NewOrder("年糕", 3.5, True)})
    assert _data["payload"] == {"dish": "年糕", "price": 3.5, "paid": True}, (
        "使用 asdict 导出当前对象的所有字段，增加字段时也不能丢失。"
    )
