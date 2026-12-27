with _check_cases.case("基础示例"):
    assert solve_n_queens(4) == 2
    assert solve_n_queens(1) == 1
    assert solve_n_queens(8) == 92

with _check_cases.case("无解棋盘"):
    assert solve_n_queens(2) == 0 and solve_n_queens(3) == 0, "没有可行摆法时返回 0。"
