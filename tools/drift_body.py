"""The markdown of a tracking issue: what is out of date, how to re-witness it, how to submit."""

from __future__ import annotations

from drift_grace import GRACE_DAYS

from agentseam import harness, staleness
from agentseam._data import load
from agentseam.contract import PRE_TOOL, PROMPT_SUBMIT, STOP
from agentseam.matrix_data import MATRIX
from agentseam.probe import manual_driver

#: The gates `agentseam probe run` can wire a probe at; every other event needs the capture kit.
EXPERIMENTABLE_EVENTS = (PROMPT_SUBMIT, PRE_TOOL, STOP)

VERSION_PLACEHOLDER = "<version>"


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
        "current release and is either current or has evidence at most %d days old, with no new" % GRACE_DAYS,
        "major version.",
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
