"""The tracking issue watch_versions.py keeps per agent: its body, and the `gh` calls."""

from __future__ import annotations

import json
import re
import subprocess

from drift_body import issue_body_for_agent
from drift_grace import GRACE_DAYS, grace_left

from agentseam import staleness

#: Labels a tracking issue is created with. Created with --force if the repo lacks them.
ISSUE_LABELS = ("evidence", "help wanted")
_LABEL_COLORS = {"evidence": "0e8a16", "help wanted": "128a0c"}

#: The source error of an agent that publishes no release feed to compare against.
NO_SOURCE = "no-source"

#: Far above any real backlog; a full page is treated as truncated, never as "no issue".
ISSUE_LIMIT = 10000

#: What one measured row says about whether its agent's issue may close.
_CURRENT, _IN_GRACE, _NO_FEED, _OPEN = "current", "in-grace", "no-feed", "open"


def issue_title(agent):
    """The stable title of an agent's one tracking issue."""
    return "evidence: %s — re-witness wanted" % agent


def _title_pattern(agent):
    """Matches the stable title and the older one that carried a version."""
    return re.compile(r"evidence: %s(?: \S+)? — re-witness wanted" % re.escape(agent))


def needs_evidence(row):
    """Stale, or drifted past the grace."""
    if row["verdict"] == staleness.DRIFTED:
        return grace_left(row) is None
    return row["verdict"] == staleness.STALE


def agents_needing_issues(rows):
    """Agents with rows that need new evidence, each with just those rows."""
    by_agent = {}
    for r in rows:
        if needs_evidence(r):
            by_agent.setdefault(r["agent"], []).append(r)
    return dict(sorted(by_agent.items()))


def _state(row):
    if row["verdict"] == staleness.FRESH:
        return _CURRENT
    if grace_left(row) is not None:
        return _IN_GRACE
    if row["verdict"] == staleness.UNCHECKED and row.get("source_error") == NO_SOURCE:
        return _NO_FEED
    return _OPEN


def _grace_comment(agent, rows):
    versions = sorted({r["current_version"] for r in rows if grace_left(r) is not None})
    return (
        "A newer `%s` is published (%s). The evidence taken against an older version is at most %d days old "
        "and no new major version has shipped, so nothing needs re-witnessing yet. A tracking issue is opened "
        "again if that evidence ages past %d days or a new major version ships."
        % (agent, ", ".join("`%s`" % v for v in versions), GRACE_DAYS, GRACE_DAYS)
    )


def agents_settled(rows):
    """Agents whose tracking issue can close, each with the closing comment that is true of it.

    Every measured row was compared and is fresh or drifted within the grace; or the agent has
    no release feed, so nothing can be compared, and no measured row is stale. An unreachable
    feed settles nothing.
    """
    measured = {}
    for r in rows:
        found = measured.setdefault(r["agent"], [])
        if r["verdict"] != staleness.UNMEASURED:
            found.append(r)
    settled = {}
    for agent, found in sorted(measured.items()):
        states = {_state(r) for r in found}
        if states == {_CURRENT}:
            settled[agent] = (
                "Every measured event for `%s` was compared with the current release and is current." % agent
            )
        elif states and states <= {_CURRENT, _IN_GRACE}:
            settled[agent] = _grace_comment(agent, found)
        elif states == {_NO_FEED}:
            settled[agent] = (
                "Evidence for every measured event of `%s` is within %d days. No release feed exists for it, "
                "so no version was compared." % (agent, staleness.STALE_AFTER_DAYS)
            )
    return settled


def _gh(*arguments):
    command = ["gh", *arguments]
    return subprocess.run(command, check=True, capture_output=True, text=True)  # noqa: S603


def _ensure_labels():
    for label in ISSUE_LABELS:
        subprocess.run(  # noqa: S603, S607
            ["gh", "label", "create", label, "--color", _LABEL_COLORS[label], "--force"],
            check=False,
            capture_output=True,
            text=True,
        )


def _bot_issues():
    """Every open issue a bot authored; a person's issue is never ours to edit or close."""
    result = _gh("issue", "list", "--state", "open", "--limit", str(ISSUE_LIMIT), "--json", "number,title,author")
    found = json.loads(result.stdout)
    if len(found) >= ISSUE_LIMIT:
        raise RuntimeError("open issue list hit the %d limit; refusing to risk a duplicate" % ISSUE_LIMIT)
    return [issue for issue in found if (issue.get("author") or {}).get("is_bot")]


def _tracking(issues, agent):
    """`agent`'s tracking issue numbers, newest first."""
    pattern = _title_pattern(agent)
    return sorted((i["number"] for i in issues if pattern.fullmatch(i["title"])), reverse=True)


def _upsert(agent, agent_rows, numbers):
    title = issue_title(agent)
    body = issue_body_for_agent(agent, agent_rows)
    if numbers:
        _gh("issue", "edit", str(numbers[0]), "--title", title, "--body", body)
        return "updated: #%d %s" % (numbers[0], title)
    labels = [part for label in ISSUE_LABELS for part in ("--label", label)]
    _gh("issue", "create", "--title", title, "--body", body, *labels)
    return "opened: %s" % title


def _close(agent, number, comment):
    _gh("issue", "close", str(number), "--reason", "completed", "--comment", comment)
    return "closed: #%d %s" % (number, issue_title(agent))


def open_issues(rows):
    """Open, update or close each agent's tracking issue. Returns one line per action."""
    _ensure_labels()
    issues = _bot_issues()
    done = [_upsert(agent, found, _tracking(issues, agent)) for agent, found in agents_needing_issues(rows).items()]
    for agent, comment in agents_settled(rows).items():
        done += [_close(agent, number, comment) for number in _tracking(issues, agent)]
    return done
