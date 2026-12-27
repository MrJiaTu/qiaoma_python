assert type(age) is int, "age 应该是整数 int，不是字符串"
assert isinstance(height_cm, float) and height_cm == 172.5, "请保留原身高"
assert is_student is True, "is_student 应该是 True"

_check_cases(
    ("name", "age", "greeting"),
    [
        ("个人名片", None, ("李雷", 20, "我叫李雷，今年20岁")),
        ("不同姓名", {"name": "韩梅梅"}, ("韩梅梅", 20, "我叫韩梅梅，今年20岁")),
        ("年龄变化", {"age": "9"}, ("李雷", 9, "我叫李雷，今年9岁")),
    ],
    "名片应保留姓名并把年龄转为整数。问候语要使用名片上的姓名和年龄。",
)
