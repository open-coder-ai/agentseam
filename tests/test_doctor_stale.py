"""`doctor` fails on stale evidence by default; `--no-fail-on-stale` reports it and exits 0."""

from __future__ import annotations

import pytest

from agentseam import cli, cli_report


@pytest.fixture
def stale_matrix(monkeypatch):
    row = dict(cli_report.MATRIX["claude_code"])
    row["verified"] = {"basis": "live-run", "version": "1.0.0", "date": "2000-01-01"}
    monkeypatch.setattr(cli_report, "MATRIX", {"claude_code": row})


@pytest.mark.parametrize(("flags", "code"), [([], 1), (["--no-fail-on-stale"], 0)])
def test_stale_row_is_printed_and_only_fails_without_the_flag(stale_matrix, tmp_path, capsys, flags, code):
    assert cli.main(["doctor", "--repo", str(tmp_path), *flags]) == code
    assert "verified=2000-01-01 (stale, 1.0.0," in capsys.readouterr().out
