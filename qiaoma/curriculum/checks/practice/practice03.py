with _check_cases.case("首次缺水"):
    assert refill_at(500, [200, 300, 50]) == 3, "前两段刚好喝完 500 毫升，第三段才缺水。"
    assert refill_at(100, [150]) == 1, "第一段就缺水时，路段编号为 1。"
    assert refill_at(6, [4, 4, 4]) == 2, "每走完一段要扣掉用水量，水量首次不足就停止。"

with _check_cases.case("刚好够用"):
    assert refill_at(10, [2, 0, 8]) == 0, "所有路段的用水总量刚好等于初始水量，够用。"

with _check_cases.case("空壶与空路线"):
    assert refill_at(0, [0, 0, 1]) == 3, "需水量为零的路段可以空壶走完。"
    assert refill_at(8, []) == 0, "空路线不需要补水。"
