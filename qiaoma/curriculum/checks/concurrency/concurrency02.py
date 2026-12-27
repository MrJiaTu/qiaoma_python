_expected = ["页0", "页1", "页2"]

with _check_cases.case("抓取三个页面"):
    assert count == 3 and sorted(pages) == _expected, "等三个线程抓取不同页面后再汇总。"

with _check_cases.case("慢线程也要等"):
    _trial = _check_cases.replay_threads(3)
    assert _trial.get("count") == 3 and sorted(_trial["pages"]) == _expected, (
        "等最后一个线程也完成后再统计页数。"
    )
