_check_cases(
    "timeout",
    [
        ("缺少配置", None, 30),
        ("设定超时", {"config": {"host": "example.org", "timeout": 12}}, 12),
        ("显式设为零", {"config": {"timeout": 0}}, 0),
    ],
    "只在缺少 timeout 这个键时使用默认值，配置中的 0 也有效。",
)
