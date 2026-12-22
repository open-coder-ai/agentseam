"""The tracking issue's lifecycle against a stubbed `gh`, and the rows that drive it."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date

import pytest

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
sys.path.insert(0, TOOLS)

import drift_issues  # noqa: E402
import watch_versions  # noqa: E402

TODAY = date(2026, 12, 21)
DASH = "— re-witness wanted"


def _row(agent="claude_code", verdict="drifted", event=None, current="2.0.0", **extra):
    row = {
        "agent": agent,
        "event": event,
        "verdict": verdict,
        "recorded_version": "1.0.0",
        "current_version": current,
        "age_days": 100,
    }
    row.update(extra)
    return row


def _issue(number, title, *, bot=True):
    return {"number": number, "title": title, "author": {"is_bot": bot}}


@pytest.fixture
def gh(monkeypatch):
    """A stub `gh`: set `.issues`, then read back the mutating calls from `.calls`."""

    class Stub:
        issues = ()
        calls = []

    stub = Stub()
    stub.calls = []

    def run(command, **_kwargs):
        assert command[0] == "gh"
        if command[1:3] == ["issue", "list"]:
            assert int(command[command.index("--limit") + 1]) >= 1000
            return subprocess.CompletedProcess(command, 0, json.dumps(list(stub.issues)), "")
        if command[1] == "issue":
            stub.calls.append(command[2:])
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(drift_issues.subprocess, "run", run)
    return stub


def _verbs(stub):
    return [call[0] for call in stub.calls]


def test_creates_one_issue_when_none_exists(gh):
    drift_issues.open_issues([_row()])
    assert _verbs(gh) == ["create"]
    assert "evidence: claude_code %s" % DASH in gh.calls[0]
    assert gh.calls[0].count("--label") == 2


def test_a_legacy_title_is_adopted_and_retitled(gh):
    gh.issues = [_issue(7, "evidence: claude_code 1.5.0 %s" % DASH)]
    drift_issues.open_issues([_row()])
    assert _verbs(gh) == ["edit"]
    assert gh.calls[0][1:4] == ["7", "--title", "evidence: claude_code %s" % DASH]
    assert "2.0.0" in gh.calls[0][gh.calls[0].index("--body") + 1]


def test_a_new_release_edits_instead_of_creating(gh):
    gh.issues = [_issue(3, "evidence: claude_code %s" % DASH)]
    drift_issues.open_issues([_row(current="3.0.0")])
    assert _verbs(gh) == ["edit"]


def test_the_newest_duplicate_is_the_one_edited(gh):
    gh.issues = [_issue(n, "evidence: claude_code 1.%d.0 %s" % (n, DASH)) for n in (4, 11, 9)]
    drift_issues.open_issues([_row()])
    assert [call[:2] for call in gh.calls] == [["edit", "11"]]


def test_a_persons_lookalike_is_ignored(gh):
    gh.issues = [_issue(5, "evidence: claude_code %s" % DASH, bot=False)]
    drift_issues.open_issues([_row()])
    assert _verbs(gh) == ["create"]
    drift_issues.open_issues([_row(verdict="fresh")])
    assert _verbs(gh) == ["create"]


def test_agents_sharing_a_prefix_are_not_confused(gh):
    gh.issues = [_issue(1, "evidence: grok_build %s" % DASH), _issue(2, "evidence: grok_build 1.0 %s" % DASH)]
    drift_issues.open_issues([_row(agent="grok")])
    assert _verbs(gh) == ["create"]


def test_closes_every_tracking_issue_as_completed_when_fresh(gh):
    gh.issues = [_issue(1, "evidence: claude_code 1.0 %s" % DASH), _issue(2, "evidence: claude_code %s" % DASH)]
    drift_issues.open_issues([_row(verdict="fresh")])
    assert sorted(call[1] for call in gh.calls) == ["1", "2"]
    assert all(call[0] == "close" and call[call.index("--reason") + 1] == "completed" for call in gh.calls)


@pytest.mark.parametrize("verdict", ["unchecked", "undated"])
def test_an_uncompared_row_closes_nothing(gh, verdict):
    gh.issues = [_issue(1, "evidence: claude_code %s" % DASH)]
    rows = [_row(event="stop", verdict="fresh"), _row(event="pre_tool", verdict=verdict, current=None)]
    drift_issues.open_issues(rows)
    assert gh.calls == []


def test_an_unreachable_source_closes_nothing(gh, monkeypatch):
    monkeypatch.setattr(watch_versions, "latest_version", lambda _source: (None, "unreachable: URLError"))
    rows = watch_versions.check(["claude_code", "codex_cli"], today=TODAY)
    assert drift_issues.agents_settled(rows) == {}


def _uncompared(event, error, verdict="unchecked"):
    return _row(agent="cursor", event=event, verdict=verdict, current=None, source_error=error)


def test_no_release_feed_closes_once_nothing_is_stale(gh):
    gh.issues = [_issue(1, "evidence: cursor %s" % DASH)]
    drift_issues.open_issues([_uncompared("stop", "no-source"), _uncompared("pre_tool", "no-source")])
    assert _verbs(gh) == ["close"]
    comment = gh.calls[0][gh.calls[0].index("--comment") + 1]
    assert "within 90 days" in comment
    assert "no version was compared" in comment


def test_no_release_feed_with_a_stale_row_stays_open(gh):
    gh.issues = [_issue(1, "evidence: cursor %s" % DASH)]
    drift_issues.open_issues([_uncompared("stop", "no-source"), _uncompared("pre_tool", "no-source", "stale")])
    assert _verbs(gh) == ["edit"]


def test_an_unreachable_feed_with_recent_evidence_stays_open(gh):
    gh.issues = [_issue(1, "evidence: cursor %s" % DASH)]
    drift_issues.open_issues([_uncompared("stop", "unreachable: URLError")])
    assert gh.calls == []


def test_unmeasured_rows_neither_open_nor_block_closing(gh):
    gh.issues = [_issue(1, "evidence: claude_code %s" % DASH)]
    drift_issues.open_issues([_row(event="skill_shell", verdict="unmeasured")])
    assert gh.calls == []
    drift_issues.open_issues([_row(event="stop", verdict="fresh"), _row(event="skill_shell", verdict="unmeasured")])
    assert _verbs(gh) == ["close"]


def test_a_full_issue_list_is_an_error_not_a_duplicate(gh, monkeypatch):
    monkeypatch.setattr(drift_issues, "ISSUE_LIMIT", 1000)
    gh.issues = [_issue(n, "other") for n in range(1000)]
    with pytest.raises(RuntimeError):
        drift_issues.open_issues([_row()])
    assert gh.calls == []


def test_stale_with_no_current_version_opens_an_issue_that_reads_correctly(gh):
    rows = [_row(agent="cursor", verdict="stale", event="stop", current=None)]
    drift_issues.open_issues(rows)
    body = gh.calls[0][gh.calls[0].index("--body") + 1]
    assert "None" not in body
    assert "--agent-version <version>" in body
    assert "older than 90 days" in body
    assert "has no release feed" in body
    assert "by hand" not in body


def test_a_desktop_app_is_offered_the_manual_driver():
    body = drift_issues.issue_body_for_agent("cursor", [_row(agent="cursor", event="stop")])
    assert "--driver manual --event all" in body


def test_an_app_with_no_harness_row_gets_only_the_manual_command():
    body = drift_issues.issue_body_for_agent("vscode_copilot", [_row(agent="vscode_copilot", event="stop")])
    assert "--event all --driver manual" in body
    assert "{prompt}" not in body


def test_an_agent_without_a_harness_row_gets_a_bare_prompt_template():
    body = drift_issues.issue_body_for_agent("windsurf", [_row(agent="windsurf", event="stop")])
    assert "--driver '<your-client-command> {prompt}'" in body
    assert "--driver harness" not in body


def test_non_gate_events_go_to_the_capture_kit():
    body = drift_issues.issue_body_for_agent("claude_code", [_row(event="post_tool"), _row(event="session_end")])
    assert "`post_tool`, `session_end`" in body
    assert "capture.py install --agent claude_code" in body
    assert "capture.py uninstall --agent claude_code" in body
    assert "**not** that anything can be blocked" in body
    assert "agentseam probe run" not in body


def test_events_sharing_a_version_use_their_record_not_the_rows(monkeypatch):
    """A row re-dated by a payload capture must not hide older per-event evidence."""
    old = {"basis": "live-run-partial", "version": "1.0.0", "date": "2026-08-28"}
    newer = dict(old, date="2026-12-01")
    monkeypatch.setattr(watch_versions, "_event_versions", lambda _agent: [("stop", newer), ("post_tool", old)])
    monkeypatch.setattr(watch_versions, "latest_version", lambda _source: ("3.0.0", None))
    monkeypatch.setitem(watch_versions.EVIDENCE, "codex_cli", dict(old, version="2.0.0", date="2026-12-20"))
    (row,) = watch_versions.check(["codex_cli"], today=TODAY)
    assert (row["event"], row["recorded_version"], row["age_days"]) == (None, "1.0.0", 115)
    assert row["events"] == ["stop", "post_tool"]


def test_an_agent_with_no_events_keeps_its_row_record(monkeypatch):
    record = {"basis": "live-run", "version": "2.0.0", "date": "2026-12-20"}
    monkeypatch.setattr(watch_versions, "_event_versions", lambda _agent: [])
    monkeypatch.setattr(watch_versions, "latest_version", lambda _source: ("2.0.0", None))
    monkeypatch.setitem(watch_versions.EVIDENCE, "codex_cli", record)
    (row,) = watch_versions.check(["codex_cli"], today=TODAY)
    assert (row["verdict"], row["recorded_version"]) == ("fresh", "2.0.0")
