with _check_cases.case("先打折后满减"):
    assert final == 140.0, "200 打八折后再减 20，留意先后顺序。"

with _check_cases.case("空流水线"):
    assert pipe([])(25) == 25, "没有优惠时保留原价。"

with _check_cases.case("多次使用同一组优惠"):
    _apply = pipe([lambda p: p + 1, lambda p: p * 3, lambda p: p - 5])
    assert _apply(7) == 19 and _apply(4) == 10, (
        "每次都按顺序传递上一步的结果，避免取出并删除规则。"
    )
