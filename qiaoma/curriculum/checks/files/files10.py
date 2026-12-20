import json as _json
from pathlib import Path as _Path

with _check_cases.case("保存与读取"):
    _saved = _json.loads(_Path("wallet.json").read_text(encoding="utf-8"))
    assert _saved == {"balance": 88.5} and balance == 88.5, (
        "请用 JSON 格式保存并读出余额。"
    )

with _check_cases.case("更换余额"):
    _changed = _check_cases.replay({"wallet": {"balance": 16.25}})
    _saved = _json.loads(_Path("wallet.json").read_text(encoding="utf-8"))
    assert _saved == {"balance": 16.25} and _changed["balance"] == 16.25, (
        "请将实际 wallet 中的金额写入文件。"
    )

with _check_cases.case("读取最新金额"):
    assert _check_cases.replay_file("wallet.json", '{"balance": 0}')["balance"] == 0, (
        "请从文件里解析最新余额，不要直接沿用写入前的值。"
    )
