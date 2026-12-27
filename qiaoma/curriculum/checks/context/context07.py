from pathlib import Path as _Path

with _check_cases.case("打包结束"):
    assert cleaned is True and not _Path("tmp_build").exists(), "退出 with 后应清理临时目录。"

with _check_cases.case("嵌套内容"):
    _other = _Path("another_build")
    with TempDir(str(_other)) as _folder:
        assert _other.is_dir() and _Path(_folder).resolve() == _other.resolve(), "请创建并返回传入的目录。"
        (_other / "data").mkdir()
        (_other / "data/a.txt").write_text("练习", encoding="utf-8")
    assert not _other.exists(), "退出时应清理本次创建的目录及全部内容。"

with _check_cases.case("打包中断"):
    _failed = _Path("failed_build")
    try:
        with TempDir(str(_failed)):
            raise ValueError("打包中断")
    except ValueError:
        pass
    assert not _failed.exists(), "即使打包失败也要清理本次新建的目录。"

with _check_cases.case("保护已有目录"):
    _old = _Path("old_build")
    _old.mkdir()
    (_old / "note.txt").write_bytes(b"keep")
    try:
        with TempDir(str(_old)):
            pass
    except FileExistsError:
        pass
    assert (_old / "note.txt").is_file() and (_old / "note.txt").read_bytes() == b"keep", (
        "不能清理已有目录。创建时去掉 exist_ok=True，让已有目录触发 FileExistsError。"
    )
