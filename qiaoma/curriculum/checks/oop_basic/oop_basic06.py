with _check_cases.case("开馆时间"):
    assert hours == "9:00-21:00", "开馆时间应为 9:00-21:00。"

with _check_cases.case("通过类访问"):
    assert Library.opening_hours == "9:00-21:00", "请把 opening_hours 设为类属性。"

with _check_cases.case("所有分馆同步"):
    _a, _b = Library(), Library()
    Library.opening_hours = "8:00-20:00"
    assert _a.opening_hours == _b.opening_hours == Library.opening_hours, (
        "如果在 __init__ 内给实例又设置了同名属性，类上的变化就会被挡住。"
    )
