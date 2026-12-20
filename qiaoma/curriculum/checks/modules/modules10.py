from unittest.mock import patch as _patch

with _check_cases.case("不重复中奖"):
    assert len(winners) == 2 and len(set(winners)) == 2, "要抽出两名不同的幸运儿。"
    assert all(w in numbers for w in winners), "中奖号码必须来自抽奖池。"

with _check_cases.case("替换抽奖池"):
    _pool = ["B5", "B3", "B6", "B1"]
    _chosen = _check_cases.replay({"numbers": _pool.copy()})["winners"]
    assert (
        len(_chosen) == 2 and len(set(_chosen)) == 2 and set(_chosen) <= set(_pool)
    ), "请使用当前号码列表，抽出两个不重复的号码。"

with _check_cases.case("采纳抽样结果"):
    # 指定抽样返回值，避免依赖两次随机结果恰好不同。
    with _patch("random.sample", return_value=["A005", "A003"]) as _draw:
        _chosen = _check_cases.replay()["winners"]
    assert _draw.called and len(_chosen) == 2 and set(_chosen) == {"A005", "A003"}, (
        "使用 random.sample 抽取 2 个号码，并把返回结果保存为 winners。"
    )
