_check_cases(
    "is_photo",
    [
        ("照片文件", None, True),
        ("文档文件", {"filename": "说明.txt"}, False),
        ("双扩展名", {"filename": "照片.jpg.bak"}, False),
        ("缺少分隔点", {"filename": "素材jpg"}, False),
    ],
    "检查文件名是否以 .jpg 结尾，扩展名前的点也要匹配。",
)
