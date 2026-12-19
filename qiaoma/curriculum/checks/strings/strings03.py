_check_cases(
    "normalized",
    [
        ("混合大小写", None, "lilei@example.com"),
        ("全大写", {"email": "AMY.7@MAIL.CN"}, "amy.7@mail.cn"),
        ("已经小写", {"email": "bob@example.org"}, "bob@example.org"),
    ],
    "邮箱的前半段和域名都要转成小写，数字和标点保持不变。",
)
