class Snowflake:
    # 从低位到高位依次放序号、机器号、时间戳。
    MACHINE_BITS = 10  # 机器号 0 到 1023
    SEQ_BITS = 12  # 每台机器每毫秒可用序号 0 到 4095

    def __init__(self, machine_id):
        if not isinstance(machine_id, int) or not 0 <= machine_id < (
            1 << self.MACHINE_BITS
        ):
            raise ValueError("机器号应为 0 到 1023 的整数")
        self.machine_id = machine_id
        self.last_ts = -1
        self.seq = 0

    def next_id(self, ts):
        if not isinstance(ts, int) or ts < 0 or ts < self.last_ts:
            raise ValueError("时间戳应为非负整数，且不能倒退")
        if ts != self.last_ts:
            self.last_ts = ts
            self.seq = 0
        elif self.seq + 1 >= (1 << self.SEQ_BITS):
            raise OverflowError("本毫秒序号已用完，请在下一毫秒重试")
        else:
            self.seq += 1
        prefix = (ts << self.MACHINE_BITS) | self.machine_id
        return (prefix << self.SEQ_BITS) | self.seq
