"""The staleness watcher's per-agent tracking issue: grouping, title, and self-sufficient body.

`check()`'s own network-touching path is exercised by test_staleness.py through the pure
`staleness` module; this file is about what happens once a row has already drifted --
grouping rows into one issue per agent, and the body a stranger with the agent installed
needs with nothing else.
"""

from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

import pytest

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
sys.path.insert(0, TOOLS)

import drift_issues  # noqa: E402
import watch_versions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

FIXTURE_ROWS = [
    {
        "agent": "claude_code",
        "event": "pre_tool",
        "verdict": "drifted",
        "recorded_version": "2.1.247",
        "current_version": "2.1.263",
        "age_days": 40,
    },
    {
        "agent": "claude_code",
        "event": "stop",
        "verdict": "drifted",
        "recorded_version": "2.1.247",
        "current_version": "2.1.263",
        "age_days": 40,
    },
    {
        "agent": "cursor",
        "event": None,
        "verdict": "unmeasured",
        "recorded_version": "3.17.0",
        "current_version": "3.18.0",
        "age_days": 5,
    },
]


def test_agents_needing_issues_groups_by_agent_and_skips_the_undrifted():
    grouped = watch_versions.agents_needing_issues(FIXTURE_ROWS)
    assert set(grouped) == {"claude_code"}
    assert len(grouped["claude_code"]) == 2


def test_issue_title_is_stable_across_releases():
    assert drift_issues.issue_title("claude_code") == "evidence: claude_code — re-witness wanted"


def _body():
    return watch_versions.issue_body_for_agent(
        "claude_code", watch_versions.agents_needing_issues(FIXTURE_ROWS)["claude_code"]
    )


def test_issue_body_is_self_sufficient_for_a_stranger():
    body = _body()
    for wanted in (
        "claude_code",
        "2.1.247",
        "2.1.263",
        "--record",
        "git clone https://github.com/open-coder-ai/agentseam",
        "pip install -e .",
        "open a PR",
        "Evidence report",
        "never counts as a re-witness",
        "`verified` record",
        "updates this issue in place",
    ):
        assert wanted in body
    assert "pip install agentseam" not in body
    assert "tools/experiment.py" not in body


def test_issue_body_names_only_the_out_of_date_gates():
    body = _body()
    assert "--event pre_tool" in body
    assert "--event stop" in body
    assert "--event prompt_submit" not in body
    assert "capture.py" not in body
    assert body.count("agentseam probe run") == 2
    assert "--driver harness" in body


def test_workflow_delegates_to_open_issues():
    """act-free assertion on the YAML: the report job is one call to --open-issues."""
    text = (ROOT / ".github" / "workflows" / "staleness.yml").read_text(encoding="utf-8")
    assert "--open-issues" in text
    assert "issues: write" in text


def test_open_issues_carries_both_labels():
    assert set(drift_issues.ISSUE_LABELS) == {"evidence", "help wanted"}


@pytest.mark.parametrize(("tag", "verdict", "behind"), [("1.120.0", "drifted", True), ("1.110.0", "fresh", False)])
def test_vscode_bare_tags_compare_against_an_open_ended_build(monkeypatch, tag, verdict, behind):
    record = {"basis": "live-run-partial", "version": "1.110+", "date": "2000-01-01"}
    monkeypatch.setattr(watch_versions, "_event_versions", lambda _agent: [("pre_tool", record)])
    monkeypatch.setattr(watch_versions, "_get_json", lambda _url: {"tag_name": tag})
    (row,) = watch_versions.check(["vscode_copilot"], today=date(2000, 1, 2))
    assert (row["verdict"], row["behind"], row["current_version"]) == (verdict, behind, tag)
    assert row["source_error"] is None
