with _check_cases.case("渠道顺序"):
    assert channels == ["支付宝", "微信"], "渠道表应包含两个渠道。"

with _check_cases.case("类属性"):
    assert issubclass(Alipay, Payment) and issubclass(WechatPay, Payment), "请保留支付渠道的继承关系。"
    assert "支付宝" in Alipay.channels and WechatPay.channels == channels, "请将渠道记录在类属性中。"
