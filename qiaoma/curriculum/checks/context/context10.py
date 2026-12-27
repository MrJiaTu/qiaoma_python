with _check_cases.case("使用完释放"):
    assert status == "空闲", "退出后应释放会议室。"

with _check_cases.case("再次进入"):
    with Room():
        assert status == "使用中", "进入会议室时设置使用中。"
    assert status == "空闲", "每次退出时都应释放会议室。"

with _check_cases.case("会议中断"):
    try:
        with Room():
            raise RuntimeError("中断")
    except RuntimeError:
        pass
    assert status == "空闲", "会议中断也应恢复空闲状态。"
