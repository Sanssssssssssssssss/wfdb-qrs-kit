from __future__ import annotations

import json

from wfdb_qrs_kit.cli import main


def test_cli_doctor(tmp_path, capsys) -> None:
    rc = main(["doctor", "--cache-dir", str(tmp_path)])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["cache_dir"] == str(tmp_path)
    assert payload["package_version"]
