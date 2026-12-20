_check_cases(
    ("success", "attempts"),
    [
        ("第三次成功", None, (True, 3)),
        ("首次成功", {"results": [True, False, False]}, (True, 1)),
        ("第二次成功", {"results": [False, True, True]}, (True, 2)),
        ("三次都失败", {"results": [False, False, False]}, (False, 3)),
    ],
    "每次请求后记录一次尝试，只有成功时才退出。三次失败时 success 仍应为 False。",
)
