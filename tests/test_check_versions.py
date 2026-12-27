"""判题子进程与进度写入之间，文件可能被课程升级或编辑器改写。"""

from contextlib import contextmanager
from datetime import date, timedelta

import pytest

from qiaoma.app import QiaomaApp
from qiaoma.cli import main
from qiaoma.core import runner, state
from qiaoma.core.manifest import load_manifest
from qiaoma.core.state import State


@pytest.mark.parametrize("file", ["answer", "check"])
def test_subprocess_does_not_run_files_replaced_after_validation(
    workspace, monkeypatch, file
):
    ex = load_manifest(workspace).exercise("variables01")
    path = ex.path(workspace) if file == "answer" else ex.check_path(workspace)
    launch = runner.subprocess.run

    def replace_before_launch(*args, **kwargs):
        path.write_text(
            "# 我还没做完\nopen('unexpected', 'w').close()\nchange = 65\nassert True\n",
            encoding="utf-8",
        )
        return launch(*args, **kwargs)

    monkeypatch.setattr(runner.subprocess, "run", replace_before_launch)
    result = runner.run_check(workspace, ex)
    assert not (workspace / "unexpected").exists()
    assert result.internal_error and not result.counts_as_attempt
    assert "更改" in result.message


def _upgrade_at_save(workspace, monkeypatch):
    original = state.workspace_lock
    check = workspace / "checks/variables/variables01.py"

    @contextmanager
    def upgrade(root):
        with original(root):
            check.write_bytes(b"assert change == 7\n")
            yield

    monkeypatch.setattr(state, "workspace_lock", upgrade)


@pytest.mark.parametrize("answer", [b"change = 65", b"change = 7"])
def test_cli_does_not_record_results_of_an_old_checker(
    workspace, monkeypatch, capsys, answer
):
    (workspace / "exercises/variables/variables01.py").write_bytes(answer)
    _upgrade_at_save(workspace, monkeypatch)
    with pytest.raises(SystemExit) as exit_code:
        main(["-w", str(workspace), "run", "variables01"])
    assert exit_code.value.code == 1
    assert "检查文件已更改" in capsys.readouterr().out
    assert not (workspace / "state.json").exists()


@pytest.mark.parametrize("review", [False, True])
async def test_tui_discards_old_checker_even_for_a_review_copy(
    workspace, monkeypatch, review
):
    if review:
        with State.load(workspace).edit() as saved:
            saved.record_result(
                "variables01", "passed", today=date.today() - timedelta(days=1)
            )
    app = QiaomaApp(workspace)
    async with app.run_test() as pilot:
        screen = app.screen
        if review:
            screen.load_exercise("variables01", review="due", queue=["variables01"])
            screen.editor.load_text("change = 65")
            await pilot.pause()
        before = (workspace / "state.json").read_bytes()
        _upgrade_at_save(workspace, monkeypatch)
        await pilot.press("ctrl+s")
        await app.workers.wait_for_complete()
        assert (workspace / "state.json").read_bytes() == before
        assert screen._next_id is None
        assert "检查文件已更改" in str(screen.result_panel.render())
