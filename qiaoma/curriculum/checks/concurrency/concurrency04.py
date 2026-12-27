import queue as _queue

with _check_cases.case("按顺序取单"):
    assert taken == ["订单0", "订单1", "订单2"] and count == 3, (
        "要记录从队列中取出的订单本身，请检查 taken.append 的参数。"
    )
    assert q.empty(), "消费结束后队列应为空。"

with _check_cases.case("再来两单"):
    q = _queue.Queue()
    taken = []
    q.put("加急")
    q.put("普通")
    consume()
    assert taken == ["加急", "普通"] and q.empty(), "按先进先出的顺序取完不同数量的订单。"
