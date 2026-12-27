with _check_cases.case("正常关闭连接"):
    assert conn.closed is True, "离开 with 后连接应关闭。"

with _check_cases.case("独立连接"):
    _other = DbConn()
    with _other:
        assert _other.closed is False, "使用连接时不能提前关闭。"
    assert _other.closed is True, "每个连接退出时应关闭自身。"

with _check_cases.case("查询失败"):
    _failed = DbConn()
    try:
        with _failed:
            raise RuntimeError("查询超时")
    except RuntimeError:
        pass
    assert _failed.closed is True, "查询抛出异常时也应关闭连接。"
