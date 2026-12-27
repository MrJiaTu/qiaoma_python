with _check_cases.case("步数和起点"):
    assert delivery_steps(["..#", "#..", "##."]) == 4, "每移动一格算一步，起点不计步数。"
    assert delivery_steps(["."]) == 0, "起点就是终点时，无须移动。"

with _check_cases.case("不可通行"):
    assert delivery_steps(["#."]) == -1, "起点被障碍占据，无法出发。"
    assert delivery_steps([".", "#"]) == -1, "终点被障碍占据，无法送达。"
    assert delivery_steps([".#", "#."]) == -1, "不能斜向移动，也不能跨越障碍。"

with _check_cases.case("最短路和绕行"):
    assert delivery_steps(["....", "....", "...."]) == 5, "多条路线可行时，返回最少步数。"
    assert delivery_steps(["...#", "##.#", "...#", ".###", "...."]) == 11, (
        "有的路线必须向左绕过障碍。"
    )
    assert delivery_steps([".#...", ".#.#.", "...#."]) == 10, "绕开障碍可能需要先向上走。"
    assert delivery_steps(["..#.", "..#.", "..#."]) == -1, (
        "走过所有可达格子仍找不到终点，应返回 -1。"
    )
