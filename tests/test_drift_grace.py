"""The grace a newer release gets before the watcher asks for new evidence."""

from __future__ import annotations

import os
import sys
from datetime import date, timedelta

import pytest

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
sys.path.insert(0, TOOLS)

import drift_issues  # noqa: E402
import watch_versions  # noqa: E402
from drift_grace import grace_left  # noqa: E402


def _row(verdict="drifted", age=2, current="0.180.0", recorded="0.179.0", event="stop", error=None):
    return {
        "agent": "codex_cli",
        "event": event,
        "verdict": verdict,
        "recorded_version": recorded,
        "current_version": current,
        "age_days": age,
        "source_error": error,
    }


def _needs(*rows):
    return drift_issues.agents_needing_issues(rows).get("codex_cli", [])


def _comment(*rows):
    return drift_issues.agents_settled(rows).get("codex_cli")


@pytest.mark.parametrize(("age", "left"), [(0, 30), (30, 0), (31, None), (None, None)])
def test_grace_lasts_thirty_days_and_needs_a_date(age, left):
    row = _row(age=age)
    assert grace_left(row) == left
    assert bool(_needs(row)) is (left is None)
    assert bool(_comment(row)) is (left is not None)


def test_a_new_major_version_gets_no_grace():
    row = _row(recorded="2.1.357", current="3.0.0")
    assert grace_left(row) is None
    assert _needs(row) == [row]
    assert _comment(row) is None


def test_a_zero_dot_minor_step_is_within_grace():
    assert _needs(_row()) == []


def test_only_the_rows_past_grace_are_work_and_nothing_closes():
    due, waiting = _row(age=31, event="pre_tool"), _row()
    assert _needs(due, waiting) == [due]
    assert _comment(due, waiting) is None


def test_the_grace_comment_says_what_is_true():
    comment = _comment(_row(), _row(verdict="fresh", age=60, event="pre_tool"), _row(verdict="unmeasured"))
    for wanted in ("A newer `codex_cli` is published (`0.180.0`)", "at most 30 days old", "is opened again"):
        assert wanted in comment


def test_an_all_fresh_agent_keeps_its_comment():
    comment = _comment(_row(verdict="fresh"))
    assert comment == "Every measured event for `codex_cli` was compared with the current release and is current."


@pytest.mark.parametrize("error", ["unreachable: URLError", "no-source"])
def test_a_row_in_grace_beside_an_uncompared_one_closes_nothing(error):
    uncompared = _row(verdict="unchecked", current=None, event="pre_tool", error=error)
    assert _comment(_row(), uncompared) is None


def test_open_issues_closes_with_the_grace_comment(monkeypatch):
    calls = []
    issue = {"number": 267, "title": drift_issues.issue_title("codex_cli")}
    monkeypatch.setattr(drift_issues, "_ensure_labels", lambda: None)
    monkeypatch.setattr(drift_issues, "_bot_issues", lambda: [issue])
    monkeypatch.setattr(drift_issues, "_gh", lambda *arguments: calls.append(arguments))
    drift_issues.open_issues([_row()])
    ((_, verb, number, *rest),) = calls
    assert (verb, number) == ("close", "267")
    assert rest[rest.index("--comment") + 1] == _comment(_row())


@pytest.mark.parametrize(("flags", "code"), [([], 1), (["--no-fail-on-drift"], 0), (["--json"], 1)])
def test_a_drift_in_grace_is_still_shown_and_still_sets_the_exit_code(monkeypatch, capsys, flags, code):
    taken = (date.today() - timedelta(days=2)).isoformat()
    record = {"basis": "live-run", "version": "0.179.0", "date": taken}
    monkeypatch.setattr(watch_versions, "_event_versions", lambda _agent: [("stop", record)])
    monkeypatch.setattr(watch_versions, "latest_version", lambda _source: ("0.180.0", None))
    assert watch_versions.main(["--agent", "codex_cli", *flags]) == code
    out = capsys.readouterr().out
    assert "drifted" in out
    assert ('"grace_days_left": 28' if "--json" in flags else "grace: 28d left") in out
