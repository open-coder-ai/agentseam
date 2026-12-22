"""The tracking issue watch_versions.py keeps per agent: its body, and the `gh` calls."""

from __future__ import annotations

import json
import re
import subprocess

from agentseam import harness, staleness
from agentseam._data import load
from agentseam.contract import PRE_TOOL, PROMPT_SUBMIT, STOP
from agentseam.matrix_data import MATRIX
from agentseam.probe import manual_driver

#: Labels a tracking issue is created with. Created with --force if the repo lacks them.
ISSUE_LABELS = ("evidence", "help wanted")
_LABEL_COLORS = {"evidence": "0e8a16", "help wanted": "128a0c"}

#: The gates `agentseam probe run` can wire a probe at; every other event needs the capture kit.
EXPERIMENTABLE_EVENTS = (PROMPT_SUBMIT, PRE_TOOL, STOP)

#: The source error of an agent that publishes no release feed to compare against.
NO_SOURCE = "no-source"

#: Verdicts that ask for new evidence.
NEEDS_EVIDENCE = (staleness.DRIFTED, staleness.STALE)

#: Far above any real backlog; a full page is treated as truncated, never as "no issue".
ISSUE_LIMIT = 10000

VERSION_PLACEHOLDER = "<version>"


def issue_title(agent):
    """The stable title of an agent's one tracking issue."""
    return "evidence: %s — re-witness wanted" % agent


def _title_pattern(agent):
    """Matches the stable title and the older one that carried a version."""
    return re.compile(r"evidence: %s(?: \S+)? — re-witness wanted" % re.escape(agent))


def agents_needing_issues(rows):
    """Agents with drifted or stale rows, each with just those rows."""
    by_agent = {}
    for r in rows:
        if r["verdict"] in NEEDS_EVIDENCE:
            by_agent.setdefault(r["agent"], []).append(r)
    return dict(sorted(by_agent.items()))


def agents_settled(rows):
    """Agents whose tracking issue can close, each with the closing comment that is true of it.

    Every measured row was compared and is fresh; or the agent has no release feed, so nothing
    can be compared, and no measured row is stale. An unreachable feed settles nothing.
    """
    found = {}
    for r in rows:
        states = found.setdefault(r["agent"], set())
        if r["verdict"] != staleness.UNMEASURED:
            states.add((r["verdict"], r.get("source_error")))
    settled = {}
    for agent, states in sorted(found.items()):
        if not states:
            continue
        if {verdict for verdict, _ in states} == {staleness.FRESH}:
            settled[agent] = (
                "Every measured event for `%s` was compared with the current release and is current." % agent
            )
        elif states == {(staleness.UNCHECKED, NO_SOURCE)}:
            settled[agent] = (
                "Evidence for every measured event of `%s` is within %d days. No release feed exists for it, "
                "so no version was compared." % (agent, staleness.STALE_AFTER_DAYS)
            )
    return settled


def _current_version(agent_rows):
    return next((r["current_version"] for r in agent_rows if r["current_version"]), None)


def _finding(agent, r):
    label = "`%s`" % r["event"] if r["event"] else "`%s` (all measured events)" % agent
    taken = "evidence taken against `%s`" % r["recorded_version"]
    age = "" if r["age_days"] is None else " (%d days ago)" % r["age_days"]
    current = r["current_version"]
    if r["verdict"] == staleness.DRIFTED:
        return "- %s: %s%s; `%s` is now published." % (label, taken, age, current)
    known = "the published version is `%s`" % current if current else "no current version could be read"
    return "- %s: %s%s is older than %d days; %s." % (label, taken, age, staleness.STALE_AFTER_DAYS, known)


def _events(agent, agent_rows):
    """The out-of-date events: each row's own, or every one the matrix claims."""
    found = set()
    for r in agent_rows:
        if r["event"]:
            found.add(r["event"])
        else:
            found.update(r.get("events") or (MATRIX.get(agent) or {}).get("events") or ())
    return sorted(found)


def _driver_notes(agent):
    record = harness.HARNESS.get(agent)
    if record is None:
        return [
            "agentseam records no headless invocation for `%s`, so replace the template with your" % agent,
            "client's own command and leave `{prompt}` bare (see `docs/coverage-gaps.md`). If your client",
            "cannot be driven headlessly (an IDE, say), this step cannot be run; a capture (see",
            "`tools/VERIFY.md`) still shows which payloads arrive, but not what gets blocked.",
        ]
    notes = [
        "`--driver harness` runs the `%s` command line. If the client you mean to witness is a" % record["argv"][0],
        "different one (an IDE, say), that run says nothing about it: pass your own command instead,",
        "with `{prompt}` left bare (see `docs/coverage-gaps.md`).",
    ]
    if agent in manual_driver.AGENTS:
        notes += ["", "A desktop app has no command line: use `--driver manual --event all` (see `tools/VERIFY.md`)."]
    if record.get("isolation"):
        notes += [
            "",
            "Before you run it, read the `isolation` note for `%s` in" % agent,
            "`src/agentseam/data/harness.json`: it says what the run changes and when it can measure nothing.",
        ]
    return notes


def _gate_section(agent, gates, version):
    if not gates:
        return []
    manual = agent in manual_driver.AGENTS and agent not in harness.HARNESS
    driver = "harness" if agent in harness.HARNESS else "'<your-client-command> {prompt}'"
    commands = [
        "agentseam probe run --agent %s --event %s \\\n"
        "    --driver %s \\\n"
        "    --agent-version %s --record --reporter @yourhandle" % (agent, event, driver, version)
        for event in gates
    ]
    if manual:
        run = "agentseam probe run --event all --driver manual --record"
        commands = ["%s --agent %s --agent-version %s" % (run, agent, version)]
    return [
        "## Gate events: %s" % ", ".join("`%s`" % e for e in gates),
        "",
        "```bash",
        *commands,
        "```",
        "",
        *(["It tells you what to do in the app (see `tools/VERIFY.md`)."] if manual else _driver_notes(agent)),
        "",
        "Each run adds to `src/agentseam/data/recordings/%s@%s.json`." % (agent, version),
        "",
    ]


def _capture_section(agent, others):
    if not others:
        return []
    return [
        "## Other events: %s" % ", ".join("`%s`" % e for e in others),
        "",
        "The probe cannot gate at these, so use the capture kit (see `tools/VERIFY.md`) from the clone:",
        "",
        "```bash",
        "python3 tools/capture.py install --agent %s" % agent,
        "# use %s in this directory until the events above have fired" % agent,
        "python3 tools/capture.py report",
        "python3 tools/capture.py uninstall --agent %s" % agent,
        "```",
        "",
        "A capture shows that the adapter recognises the payload, **not** that anything can be blocked.",
        "It may still refresh these events' `evidence` records, at basis `live-run-partial`, with a `method`",
        "saying the event fired and was recognised and that block, rewrite and fail mode were not exercised.",
        "It must never refresh a gate event (`prompt_submit`, `pre_tool`, `stop`).",
        "",
    ]


def _closing_note(agent, current):
    lead = "The weekly check updates this issue in place"
    if load("vendor-releases.json").get(agent, {}).get("kind") is None:
        return [
            "%s. `%s` has no release feed, so no version can be compared:" % (lead, agent),
            "it closes this once every measured event has evidence within %d days." % staleness.STALE_AFTER_DAYS,
        ]
    note = [
        "%s and closes it once every measured event has been compared with the" % lead,
        "current release and found current.",
    ]
    if current is None:
        note.append("No current version could be read this time, so it cannot close until one can.")
    return note


def issue_body_for_agent(agent, agent_rows):
    """Self-sufficient markdown: what is out of date, how to re-witness it, how to submit."""
    current = _current_version(agent_rows)
    version = current or VERSION_PLACEHOLDER
    events = _events(agent, agent_rows)
    gates = [e for e in events if e in EXPERIMENTABLE_EVENTS]
    others = [e for e in events if e not in EXPERIMENTABLE_EVENTS]
    return "\n".join(
        [
            "Evidence for `%s` is out of date:" % agent,
            "",
            *(_finding(agent, r) for r in agent_rows),
            "",
            "## Set up",
            "",
            "You need `%s` installed and working on your machine." % agent,
            "",
            "```bash",
            "git clone https://github.com/open-coder-ai/agentseam",
            "cd agentseam",
            "pip install -e .",
            "```",
            "",
            "Wherever a version appears below, use the one your client actually reports.",
            "",
            *_gate_section(agent, gates, version),
            *_capture_section(agent, others),
            "**A run against the `reference` or `recorded` driver never counts as a re-witness**;",
            "only a real, running `%s` does." % agent,
            "",
            "## Update the row",
            "",
            "In `src/agentseam/data/matrix.json`, update the `%s` row's `verified` record (version, date," % agent,
            "method) and the `evidence` records your probe run or capture supports. This check reads",
            "each event's `fail_mode` evidence, or a recording that covers the event, so an event with",
            "neither refreshed stays listed here.",
            "",
            "## Submit it",
            "",
            "- **Preferred**: open a PR with any new recording file and the `matrix.json` update,",
            "  including per-claim `test` pointers (see any recorded row for the shape).",
            '- **Or**: open an "Evidence report" issue and paste the recording JSON or capture report',
            "  for a maintainer to land.",
            "",
            *_closing_note(agent, current),
        ]
    )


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
