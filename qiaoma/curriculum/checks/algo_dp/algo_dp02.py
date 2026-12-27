import sys as _sys

with _check_cases.case("一到四级"):
    assert [climb(_i) for _i in range(1, 5)] == [1, 2, 3, 5], (
        "核对前两级的走法。之后每级都可以从前一级或前两级到达。"
    )

with _check_cases.case("复用已算出的结果"):
    _calls = 0

    def _count(frame, event, arg):
        global _calls
        if event == "call" and frame.f_code.co_filename == _check_cases.path:
            _calls += 1
            assert _calls <= 2000, "许多台阶被反复求解。试试记忆化或逐级递推。"

    _previous = _sys.getprofile()
    _sys.setprofile(_count)
    try:
        for _n, _ways in ((10, 89), (40, 165580141), (12, 233)):
            assert climb(_n) == _ways, f"请检查 {_n} 级楼梯的走法数。"
    finally:
        _sys.setprofile(_previous)
