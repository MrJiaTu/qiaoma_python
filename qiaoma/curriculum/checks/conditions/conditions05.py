_check_cases(
    "price",
    [
        ("学生票", None, 20),
        ("普通票", {"is_student": False}, 40),
    ],
    "根据 is_student 选择票价。学生享受半价，其他观众支付原价。",
)
