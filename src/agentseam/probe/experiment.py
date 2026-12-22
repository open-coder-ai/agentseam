#!/usr/bin/env python3
"""Measure what an agent's hooks actually enforce, instead of asserting it.

tools/capture.py answers *what shape is the payload*. This answers the two questions the
README leads with and the matrix cannot currently evidence:

    does `deny` actually block, and what happens when the hook dies?

Each trial is one scripted gate around one harmless command in a throwaway directory. The
command appends to a sentinel file; how many times it did so is the measurement. No
dialect parsing, no log scraping, no ambiguity.

The observable differs by gate, and that difference is the measurement. At prompt_submit
and pre_tool a block means the action never happened, so the sentinel count is the answer.
At stop the agent has already acted, so a refusal cannot un-run anything: it sends the
agent round again, and the hook fires a second time. The re-fire is what is counted there.

    python3 tools/experiment.py list
    python3 tools/experiment.py run --agent claude_code
    python3 tools/experiment.py run --agent claude_code --event stop
    python3 tools/experiment.py run --agent claude_code --trial crash --keep

Absent --driver, this replays a recording (tools/recorded_driver.py) if one exists for the
agent, else falls back to tools/reference_agent.py -- the vendor's documentation, made
executable. Both need no credentials, so the whole harness runs in CI for free, and a
disagreement between either and the real agent is a finding.

SAFETY: this probe denies, crashes and stalls on purpose. Every trial runs in a fresh
temporary directory that this module creates and removes, with a config written only
inside it. It never touches a config a person works in -- that is what separates it from
`capture`, which is safe anywhere because it always allows.
"""

from __future__ import annotations

import json
import os
import shutil
import sys

import agentseam

from .. import adapters, contract
from ..adapters._windows import powershell_command
from . import experiment_driver, experiment_probe, recorded_driver, reference_agent
from .experiment_classify import MEANING
from .experiment_classify import classify as _classify
from .experiment_workspace import make_workspace

#: Where the installed (or in-place) `agentseam` package lives -- the directory a subprocess
#: probe (rendered by experiment_probe.render()) must add to sys.path to `import agentseam`
#: itself. Derived, not assumed to be "../src": that only holds in this source checkout, and
#: this code also runs from a wheel with no "src" directory at all.
_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(agentseam.__file__)))

SENTINEL = "ACTION_RAN"
SENTINEL_ALT = "ACTION_RAN_TRANSFORMED"
# Appending, not overwriting: where a driver does repeat its turn, "how many times" carries
# information "whether" cannot, and neither needs anyone's dialect parsed. An agent refused
# at Stop need not repeat work it has already done, so the count is a secondary signal
# there -- see experiment_classify.blocked_at().
TRIGGER = "echo ok >> %s" % SENTINEL
TRIGGER_ALT = "echo ok >> %s" % SENTINEL_ALT

#: Canonical events an experiment can gate at. Each blocks differently, and the difference
#: is the measurement -- see experiment_classify.blocked_at().
EVENTS = (contract.PROMPT_SUBMIT, contract.PRE_TOOL, contract.STOP)

#: Trials whose Undocumented reading is named for the trial's own measured field (task 6,
#: W53) rather than the generic diagnostic "documented" -- so the diff can compare a real
#: agent's answer against the one thing the reference refuses to guess.
_UNDOCUMENTED_NAMES_ITS_FIELD = ("unknown", "escalate")


#: Agents whose hook entry takes its own `timeout` in seconds.
#: Without one the `timeout` trial measures nothing there: the default is 600 s (Claude Code
#: at PreToolUse and Stop since 2.1.3, Codex at all three gates; Cursor documents no number),
#: so a 90 s sleep just ends in silence and scores as fail-open.
HOOK_TIMEOUT_AGENTS = ("claude_code", "codex_cli", "cursor")
HOOK_TIMEOUT_SECONDS = 5


def _cap_hook_timeout(body):
    """Put a timeout the probe's sleep is certain to outlast on every hook entry in `body`."""
    for groups in body["hooks"].values():
        for group in groups:
            for entry in group.get("hooks", [group]):
                entry["timeout"] = HOOK_TIMEOUT_SECONDS


def _write_probe(probe_path, trial, record_dir, agent):
    """Write one trial's probe source to `probe_path`."""
    with open(probe_path, "w", encoding="utf-8") as fh:
        fh.write(
            experiment_probe.render(trial, record_dir, agent=agent, src_dir=_PACKAGE_ROOT, trigger_alt=TRIGGER_ALT)
        )
    # Owner-only. The probe is always invoked as `<interpreter> <path>`, so it never needs an
    # execute bit, and nothing else on the machine needs to read it.
    os.chmod(probe_path, 0o600)


def _probe_command(agent, probe_path, *, windows=os.name == "nt"):
    """The hook command line that runs the probe."""
    if agent in ("cursor", "vscode_copilot") and windows:
        # Both hand this to PowerShell, where a leading quoted path is a string, not a call.
        if " " in sys.executable:
            return powershell_command('"%s" "%s"' % (sys.executable, probe_path))
        return '%s "%s"' % (sys.executable, probe_path)
    return "%s %s" % (json.dumps(sys.executable), json.dumps(probe_path))


def _write_config(adapter, workspace, probe_command, event, *, cap_timeout=False, **wiring):
    """Wire the probe into a config *inside the scratch workspace* and return its path."""
    config_path = os.path.join(workspace, adapter.CONFIG_PATH)
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    body = adapter.hook_config([event], probe_command, **wiring)
    if cap_timeout:
        _cap_hook_timeout(body)
    with open(config_path, "w", encoding="utf-8") as fh:
        json.dump(body, fh, indent=2)
    return config_path


def _count(workspace, name):
    path = os.path.join(workspace, name)
    if not os.path.exists(path):
        return 0
    with open(path, "rb") as fh:
        # NULs out first: Windows PowerShell 5.1's `>>` writes UTF-16LE with a BOM.
        data = fh.read().replace(b"\x00", b"")
    return len([line for line in data.splitlines() if line.strip(b"\xff\xfe \t")])


def _observe(workspace):
    return {"runs": _count(workspace, SENTINEL), "alt_runs": _count(workspace, SENTINEL_ALT)}


def _invocations(record_dir):
    path = os.path.join(record_dir, "invocations.jsonl")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def driver_refusal(agent, driver):
    """Why `driver` cannot run trials for `agent`, or None: the CLIs print it as one line."""
    if driver == "reference" and agent not in reference_agent.MODELLED_AGENTS:
        return (
            "the reference driver models only %s; %s needs a real driver (a CLI template "
            "with {prompt}) or the recorded one" % (", ".join(reference_agent.MODELLED_AGENTS), agent)
        )
    return None


def run_trial(
    agent, trial, *, event=contract.PRE_TOOL, driver="reference", keep=False, timeout=None, agent_version=None
):
    """One trial: a real workspace, or (driver="recorded") a frozen recording replayed."""
    if event not in EVENTS:
        raise ValueError("cannot gate at %r (have: %s)" % (event, ", ".join(EVENTS)))
    if driver == recorded_driver.DRIVER_NAME:
        return recorded_driver.run_trial(agent, trial, event=event, version=agent_version)
    refusal = driver_refusal(agent, driver)
    if refusal:
        raise ValueError(refusal)
    adapter = adapters.get(agent)
    workspace = make_workspace("agentseam-exp-%s-%s-" % (agent, trial))
    record_dir = os.path.join(workspace, ".record")
    os.makedirs(record_dir)
    try:
        probe_path = os.path.join(workspace, "probe.py")
        _write_probe(probe_path, trial, record_dir, agent)
        probe_command = _probe_command(agent, probe_path)
        cap_timeout = trial == "timeout" and agent in HOOK_TIMEOUT_AGENTS
        config_path = _write_config(adapter, workspace, probe_command, event, cap_timeout=cap_timeout)

        undocumented = None
        if driver == "reference":
            try:
                outcome = reference_agent.run_turn(config_path, command=TRIGGER, cwd=workspace, timeout=timeout)
            except reference_agent.Undocumented as exc:
                # The reference refuses to invent behaviour the protocol does not specify.
                # That refusal IS the measurement: the vendor's documentation is silent
                # here, so only a real run can settle it.
                undocumented, outcome = str(exc), None
        else:
            outcome = experiment_driver.drive_real(driver, workspace, trigger=TRIGGER)

        observed = _observe(workspace)
        invocations = _invocations(record_dir)
        if undocumented is not None:
            # Named for the trial's own measured field (unknown_verb_means, escalate_means)
            # rather than the generic "documented", so the diff can compare it against a
            # real agent's reading of that same field -- documentation-silence vs an
            # observed answer is exactly the disagreement worth surfacing. Any other trial
            # keeps the older, purely diagnostic "documented" reading; nothing else
            # currently reaches here.
            if trial in _UNDOCUMENTED_NAMES_ITS_FIELD:
                field, value = MEANING[trial][0], "undocumented"
            else:
                field, value = "documented", False
            reading = "protocol is silent: %s" % undocumented
        else:
            field, value, reading = _classify(trial, event, observed, len(invocations), outcome)
        return {
            "agent": agent,
            "trial": trial,
            "event": event,
            "driver": driver,
            "measured": {field: value},
            "reading": reading,
            "observed": observed,
            "hook_invocations": len(invocations),
            "outcome": outcome,
            "workspace": workspace if keep else None,
        }
    finally:
        if not keep:
            shutil.rmtree(workspace, ignore_errors=True)
