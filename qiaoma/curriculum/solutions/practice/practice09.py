def first_slot(bookings, duration, closing):
    available = 0
    for start, end in sorted(bookings):
        if available + duration <= start:
            return available
        # 若本场完全被先前的预约覆盖，可用时间不应倒退。
        available = max(available, end)
    if available + duration <= closing:
        return available
    return -1
