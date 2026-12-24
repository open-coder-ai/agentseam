#!/usr/bin/env python3
"""Notice when an agent moves out from under its evidence.

Re-verifying sixteen agents on a schedule is not affordable and never will be. Noticing
that one of them shipped a release is nearly free, and it is the same signal: evidence
only needs re-taking when the thing it describes has changed.

    python3 tools/watch_versions.py                 # human table, exit 1 on drift
    python3 tools/watch_versions.py --json          # machine-readable, for a workflow
    python3 tools/watch_versions.py --agent claude_code
    python3 tools/watch_versions.py --open-issues   # one tracking issue per agent (drift_issues.py)

Run it on a schedule against a public repo -- Linux, no licences, no agent installs, no
credentials -- and it opens the question "is cursor's row still true?" on the day cursor
ships, rather than the day a user's policy silently fails.

**A source that cannot be reached is reported as unreachable, never as "no drift".** That
distinction is the entire value of this file: a watcher that goes quiet when the network
breaks is worse than no watcher, because it converts silence into false assurance.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

sys.path.insert(0, HERE)

from drift_body import issue_body_for_agent  # noqa: E402
from drift_grace import grace_left  # noqa: E402
from drift_issues import NO_SOURCE, agents_needing_issues, open_issues  # noqa: E402

from agentseam import recordings, staleness  # noqa: E402
from agentseam._data import load  # noqa: E402
from agentseam.matrix_data import MATRIX  # noqa: E402
from agentseam.matrix_evidence import EVIDENCE, claim_record  # noqa: E402
from agentseam.matrix_terms import CLAIM_FAIL_MODE  # noqa: E402

SOURCES = load("vendor-releases.json")
TIMEOUT_SECONDS = 20
USER_AGENT = "agentseam-version-watch"

UNREACHABLE = "unreachable"


def _get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def latest_version(source):
    """(version, error) for one release source. Exactly one of the two is None."""
    kind = (source or {}).get("kind")
    if not kind:
        return None, NO_SOURCE
    ident = source.get("id")
    try:
        if kind == "npm":
            return _get_json("https://registry.npmjs.org/%s/latest" % ident)["version"], None
        if kind == "pypi":
            return _get_json("https://pypi.org/pypi/%s/json" % ident)["info"]["version"], None
        if kind == "github_releases":
            tag = _get_json("https://api.github.com/repos/%s/releases/latest" % ident)["tag_name"]
            return tag.lstrip("v"), None
    except (urllib.error.URLError, OSError, KeyError, ValueError, TimeoutError) as exc:
        return None, "%s: %s" % (UNREACHABLE, type(exc).__name__)
    return None, "unknown source kind: %r" % (kind,)


def _event_versions(agent):
    """(event, record) for every event this agent's row claims. A gate a committed
    recording covers compares against *that* recording's version -- the frozen artifact is
    now the ground truth for it, ahead of the per-claim override it otherwise falls back to
    (task 4), which itself falls back to the row's own record."""
    row = MATRIX.get(agent) or {}
    body = recordings.load_recording(agent)
    covered = set((body or {}).get("events") or ())
    out = []
    for event in row.get("events", {}):
        if event in covered:
            out.append((event, {"basis": "live-run", "version": body["version"], "date": body["date"]}))
            continue
        record = claim_record(row, event, CLAIM_FAIL_MODE)
        out.append((event, record if record.get("version") else EVIDENCE.get(agent, {})))
    return out


def _measured(per_event):
    return [(event, r) for event, r in per_event if r.get("basis") in staleness.MEASURED_BASES]


def _shared_record(agent, per_event):
    """The one record standing for events that all name one version: a measured one if any,
    the oldest first, so the collapsed row never reads younger than its events. The row's own
    record only when there are no events."""
    records = [r for _, r in (_measured(per_event) or per_event)]
    if not records:
        return EVIDENCE.get(agent, {})
    return min(records, key=lambda r: r.get("date") or "")


def check(agents=None, today=None):
    """Every agent's evidence against its vendor's current release.

    One row per agent, unless its per-event records name different versions -- then one row
    per event, so an event witnessed more recently than the rest reads FRESH while the others
    still read their own, possibly older, drift. `events` lists the measured events a row
    stands for; `grace_days_left` is set on a drifted row that asks for nothing yet.
    """
    rows = []
    for agent in sorted(agents or EVIDENCE):
        current, error = latest_version(SOURCES.get(agent))
        per_event = _event_versions(agent)
        if len({record.get("version") for _, record in per_event}) <= 1:
            targets = [(None, _shared_record(agent, per_event), [e for e, _ in _measured(per_event)])]
        else:
            targets = [(event, record, [event]) for event, record in per_event]
        for event, record, events in targets:
            state = staleness.status(record, current_version=current, today=today)
            state.update({"agent": agent, "event": event, "events": events, "source_error": error})
            state["grace_days_left"] = grace_left(state)
            rows.append(state)
    return rows


def drifted(rows):
    """Rows whose agent has shipped since the evidence was taken."""
    return [r for r in rows if r["verdict"] == staleness.DRIFTED]


def _label(r):
    """`agent`, or `agent/event` for a row split out because one event's own evidence
    names a different version than the rest of its row (task 4)."""
    return r["agent"] if r["event"] is None else "%s/%s" % (r["agent"], r["event"])


def _note(r):
    """The table's last column: why a source could not be read, or how long a drift may wait."""
    if r["grace_days_left"] is not None:
        return "grace: %dd left" % r["grace_days_left"]
    return r["source_error"] or ""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--agent", action="append", help="repeatable; default is every agent")
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--issue-body", action="store_true", help="tracking-issue markdown, one per agent with rows needing evidence"
    )
    parser.add_argument(
        "--open-issues",
        action="store_true",
        help="open, update or close each agent's tracking issue via gh (needs GH_TOKEN)",
    )
    parser.add_argument("--fail-on-drift", action="store_true", default=True)
    parser.add_argument("--no-fail-on-drift", dest="fail_on_drift", action="store_false")
    args = parser.parse_args(argv)

    rows = check(args.agent)

    if args.open_issues:
        for line in open_issues(rows):
            print(line)
        return 0

    if args.json:
        print(json.dumps(rows, indent=2, sort_keys=True))
    elif args.issue_body:
        for agent, agent_rows in agents_needing_issues(rows).items():
            print(issue_body_for_agent(agent, agent_rows))
            print()
    else:
        print("%-24s %-11s %-12s %-12s %-9s %s" % ("agent", "verdict", "recorded", "current", "age", "note"))
        for r in rows:
            print(
                "%-24s %-11s %-12s %-12s %-9s %s"
                % (
                    _label(r),
                    r["verdict"],
                    r["recorded_version"] or "-",
                    r["current_version"] or "-",
                    "-" if r["age_days"] is None else "%dd" % r["age_days"],
                    _note(r),
                )
            )
        moved = drifted(rows)
        unreachable = [r for r in rows if (r["source_error"] or "").startswith(UNREACHABLE)]
        unusable = [r for r in rows if not r["version_comparable"]]
        print(
            "\n%d drifted, %d source(s) unreachable, %d row(s) whose recorded version is not a version"
            % (len(moved), len(unreachable), len(unusable))
        )
        if unusable:
            print("  no drift can ever be computed for: %s" % ", ".join(_label(r) for r in unusable))

    return 1 if (args.fail_on_drift and drifted(rows)) else 0


if __name__ == "__main__":
    raise SystemExit(main())
