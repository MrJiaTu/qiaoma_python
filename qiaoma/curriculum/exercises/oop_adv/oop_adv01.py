# ============================================================
# 面向对象进阶 01 · 抽象支付接口
# ============================================================
# 【场景】收银台调用 pay 时，支付渠道必须提供具体实现。
# 【任务】若子类没有重写 pay，调用时应抛出 NotImplementedError。
# 【完成】修好后删除文件里的未完成标记行。
# ============================================================

# 我还没做完
class Payment:
    def pay(self, amount):
        pass  # 直接 pass 会被子类误当成可用实现

class CashPayment(Payment):
    pass

error = None
try:
    CashPayment().pay(10)
except NotImplementedError:
    error = "必须实现"
