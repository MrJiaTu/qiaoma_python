with _check_cases.case("退出后关闭"):
    assert spider.closed is True, "要用 closing 保证 close() 被调用。"

with _check_cases.case("使用 closing 上下文"):
    import contextlib as _lib
    from unittest.mock import patch as _patch

    _used = []
    _original_closing = _lib.closing

    @_lib.contextmanager
    def _watch(resource):
        with _original_closing(resource) as entered:
            _used.append(entered)
            yield entered

    with _patch.object(_lib, "closing", _watch):
        _new = _check_cases.replay()
    assert any(_s is _new["spider"] for _s in _used), "将 spider 交给 closing，进入 with 语句。"
