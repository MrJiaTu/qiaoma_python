with _check_cases.case("基础示例"):
    s = Shortener()
    codes = [s.encode(f"https://example.com/{i}") for i in range(10)]
    assert len(set(codes)) == 10
    assert all(s.decode(c) == f"https://example.com/{i}" for i, c in enumerate(codes))
    assert codes[9] == "a", "计数到 10 时 62 进制短码应是 a"
    assert s.decode("不存在") is None

with _check_cases.case("第 62 个短码"):
    _service = Shortener()
    _tags = [_service.encode(f"https://example.org/{i}") for i in range(1, 64)]
    assert _tags[60:] == ["Z", "10", "11"], "第 62 个短码需要进位。"
    assert _service.decode("10") == "https://example.org/62"
