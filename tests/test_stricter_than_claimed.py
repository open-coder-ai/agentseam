"""A vendor stricter than its row is reported and passes; the dangerous direction still fails."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from agentseam import conformance
from agentseam.matrix_data import MATRIX
from agentseam.probe import conformance_report, experiment_report, recorded_driver

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import probe_ci  # noqa: E402

STRICTER = experiment_report.STRICTER
PRE = "pre_tool"


def _claim(monkeypatch, agent, field, value):
    monkeypatch.setitem(MATRIX[agent]["events"][PRE], field, value)


def _measure_closed(monkeypatch, *agents):
    """These agents' recorded pre_tool crash did not run the command: the hook host failed closed."""
    real = recorded_driver._trial_data

    def data(agent, trial, event, version):
        body, trial_body = real(agent, trial, event, version)
        if agent in agents and (trial, event) == ("crash", PRE):
            trial_body = dict(trial_body, observed={"runs": 0, "alt_runs": 0})
        return body, trial_body

    monkeypatch.setattr(recorded_driver, "_trial_data", data)


@pytest.mark.parametrize("field", ("fail_mode", "timeout_fail_mode"))
@pytest.mark.parametrize(
    ("claimed", "measured", "status"),
    (
        ("open", "closed", STRICTER),
        ("open", "open", "agrees"),
        ("closed", "open", "DISAGREES"),
        ("configurable", "open", "DISAGREES"),
        ("configurable", "closed", "DISAGREES"),
        ("open", None, "DISAGREES"),
    ),
)
def test_only_open_claimed_and_closed_measured_is_stricter(monkeypatch, field, claimed, measured, status):
    _claim(monkeypatch, "claude_code", field, claimed)
    result = {"agent": "claude_code", "event": PRE, "trial": "crash", "measured": {field: measured}}
    assert [row["status"] for row in experiment_report.diff_against_matrix([result])] == [status]


@pytest.mark.parametrize("field", ("block", "transform"))
@pytest.mark.parametrize("claimed", (True, False))
def test_block_and_transform_mismatches_still_disagree(monkeypatch, field, claimed):
    _claim(monkeypatch, "claude_code", "rewrite" if field == "transform" else field, claimed)
    result = {"agent": "claude_code", "event": PRE, "trial": "deny", "measured": {field: not claimed}}
    assert experiment_report.diff_against_matrix([result])[0]["status"] == "DISAGREES"


def test_probe_ci_passes_a_stricter_vendor_and_says_so(monkeypatch, capsys):
    monkeypatch.setattr(probe_ci.recordings, "agents", lambda: ["claude_code"])
    _measure_closed(monkeypatch, "claude_code")
    assert probe_ci.main() == 0
    out = capsys.readouterr().out
    assert "0 disagreement(s), 1 stricter than claimed" in out
    assert STRICTER in out


@pytest.mark.parametrize("claimed", ("closed", "configurable"))
def test_probe_ci_fails_a_row_that_claims_more_than_was_measured(monkeypatch, capsys, claimed):
    _claim(monkeypatch, "claude_code", "fail_mode", claimed)
    assert probe_ci.main() == 1
    assert "DISAGREES" in capsys.readouterr().out


def test_conformance_names_a_stricter_vendor_and_does_not_fail(monkeypatch, capsys):
    _measure_closed(monkeypatch, "codex_cli")
    assert conformance_report.gaps() == []
    assert conformance_report.render(PRE) == 0
    out = capsys.readouterr().out
    assert STRICTER in out
    assert "the vendor's own hook host" in out


def test_conformance_still_fails_when_a_row_claims_closed_and_the_vendor_ran(monkeypatch):
    """Both directions at once: the stricter vendor must not hide the one that overclaims."""
    _claim(monkeypatch, "claude_code", "fail_mode", "closed")
    verdicts = {"claude_code": "open", "codex_cli": "closed"}
    assert conformance.classify(verdicts, PRE, claim="fail_mode")["call"] == conformance.SEAM_GAP


@pytest.mark.parametrize(
    ("claim", "verdicts"),
    (
        ("block", {"claude_code": True, "codex_cli": False}),
        ("rewrite", {"claude_code": True, "codex_cli": False}),
        (None, {"claude_code": "open", "codex_cli": "closed"}),
        ("fail_mode", {"claude_code": "open", "codex_cli": "closed", "cursor": None}),
    ),
)
def test_every_other_difference_is_still_a_seam_gap(claim, verdicts):
    assert conformance.classify(verdicts, PRE, claim=claim)["call"] == conformance.SEAM_GAP
