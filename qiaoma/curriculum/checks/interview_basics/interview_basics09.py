with _check_cases.case("基础示例"):
    assert same is True, "单例要求 a is b"

with _check_cases.case("再次构造"):
    _another = Config()
    assert isinstance(_another, Config) and _another is a is b is Config(), "每次构造都应返回同一个 Config 实例。"
