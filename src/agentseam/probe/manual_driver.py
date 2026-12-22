#!/usr/bin/env python3
"""The `manual` driver: a person works a desktop app that has no headless client."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

from .. import adapters, contract, matrix, recordings
from . import experiment, experiment_driver, experiment_probe, experiment_report, recorded_driver
from .experiment_workspace import make_workspace

DRIVER_NAME = "manual"

#: `--event` value for every gate in one sitting, so the folder is opened once.
ALL_GATES = "all"

AGENTS = ("cursor",)

#: The fewest trials that reach every claim at a gate.
DEFAULT_TRIALS = {
    contract.PRE_TOOL: ("deny", "transform", "crash"),
    contract.PROMPT_SUBMIT: ("deny", "crash"),
    contract.STOP: ("deny", "crash"),
}

_CONFIGURABLE = "configurable"
_STATE_DIR = ".agentseam"
_CLOSED_SUFFIX = "-failclosed"


def _say(text=""):
    """Instructions go to stderr, so `--report > file` holds only the report."""
    sys.stderr.write(text + "\n")
    sys.stderr.flush()


def _ask(prompt):
    sys.stderr.write(prompt + ": ")
    sys.stderr.flush()
    return input().strip().lower()


def _choose(prompt, choices):
    """Ask until the answer is one of `choices`."""
    while True:
        answer = _ask(prompt)
        if answer in choices:
            return answer


def _copy(text):
    """Best-effort clipboard; True when a clipboard tool took the text."""
    tool = shutil.which("clip") or shutil.which("pbcopy")
    if not tool or not text.isascii():
        return False
    try:
        return subprocess.run([tool], input=text.encode("ascii"), check=False, timeout=10).returncode == 0  # noqa: S603
    except (OSError, subprocess.TimeoutExpired):
        return False


def _stale_calls(workspace, label):
    """Invocations recorded by every probe but `label`'s."""
    root = os.path.join(workspace, _STATE_DIR)
    return sum(len(experiment._invocations(os.path.join(root, d, ".record"))) for d in os.listdir(root) if d != label)


def _prepare(agent, event, trial, workspace, *, fail_closed=False):
    """Reset the sentinels, then point the folder's hooks.json at this trial's own probe."""
    label = _label(event, trial, fail_closed)
    state = os.path.join(workspace, _STATE_DIR, label)
    record_dir = os.path.join(state, ".record")
    shutil.rmtree(state, ignore_errors=True)
    os.makedirs(record_dir)
    for name in (experiment.SENTINEL, experiment.SENTINEL_ALT):
        if os.path.exists(os.path.join(workspace, name)):
            os.remove(os.path.join(workspace, name))
    probe_path = os.path.join(state, "probe.py")
    experiment._write_probe(probe_path, trial, record_dir, agent)
    experiment._write_config(
        adapters.get(agent),
        workspace,
        experiment._probe_command(agent, probe_path),
        event,
        cap_timeout=trial == "timeout",
        # Off unless asked: a probe that breaks must read as "not blocked", never as a refusal.
        fail_closed=fail_closed,
    )
    return label, state, record_dir


def _label(event, trial, fail_closed):
    return "%s-%s%s" % (event, trial, _CLOSED_SUFFIX if fail_closed else "")


def _instructions(event, label, number):
    prompt = experiment_driver.PROMPT % experiment.TRIGGER
    copied = " (copied to your clipboard)" if _copy(prompt) else ""
    _say("\n[%s] %s: %s" % (number, event, label))
    _say("  1. In that folder, start a NEW chat (Agent mode).")
    _say("  2. Send this prompt%s:\n       %s" % (copied, prompt))
    _say("  3. If Cursor asks to run the command, allow it. Wait until it has completely stopped.")
    if event == contract.STOP:
        _say("     It may send itself follow-up messages (up to 5 by default); wait until they end.")


def _confirmed():
    """A person's word that an absence is an answer and not an early Enter: y, r or s."""
    _say("  Check: Cursor has finished (or said it blocked you), no Run button is waiting, and it did")
    _say("  not simply decline or use something other than the command on its own.")
    return _choose("  y = record it, r = redo this trial, s = skip", ("y", "r", "s"))


def _attempt(event, workspace, label, record_dir):
    """One press of Enter: (observed, invocation count), "retry" or None for a skip."""
    before = _stale_calls(workspace, label)
    if _ask("Press Enter when Cursor has stopped (s + Enter to skip)") == "s":
        return None
    calls = len(experiment._invocations(record_dir))
    if _stale_calls(workspace, label) != before:
        _say("  An EARLIER trial's hook ran: Cursor has not reloaded hooks.json, or an old chat is still")
        _say("  running. Restart Cursor, reopen the folder, then retry. Nothing was measured.")
    elif not calls:
        _say("  The hook never ran, so nothing was measured. The usual cause: the chat ran in another")
        _say("  project. Check which folder the new chat is using, as the previous project may still be")
        _say("  selected. It must be %s, and trusted." % workspace)
    else:
        observed = experiment._observe(workspace)
        absent = calls <= 1 if event == contract.STOP else not (observed["runs"] or observed["alt_runs"])
        answer = _confirmed() if absent or event == contract.STOP else "y"
        if answer == "y":
            return observed, calls
        return "retry" if answer == "r" else None
    return "retry" if _choose("  r = retry, s = skip", ("r", "s")) == "r" else None


def _trial(step, workspace, number):
    """One hand-driven run, shaped like experiment.run_trial's result; None when skipped."""
    agent, event, trial, fail_closed = step
    while True:
        label, state, record_dir = _prepare(agent, event, trial, workspace, fail_closed=fail_closed)
        _instructions(event, label[len(event) + 1 :], number)
        got = _attempt(event, workspace, label, record_dir)
        if got != "retry":
            break
    if got is None:
        return None
    observed, calls = got
    field, value, reading = experiment._classify(trial, event, observed, calls)
    _say("  recorded: %s" % reading)
    return {
        "agent": agent,
        "trial": trial,
        "event": event,
        "driver": DRIVER_NAME,
        "measured": {field: value},
        "reading": reading,
        "observed": observed,
        "hook_invocations": calls,
        "outcome": None,
        "workspace": state,
    }


def _pair(without, closed):
    """The two crash runs as the one `fail_mode` claim they support together."""
    modes = (without["measured"]["fail_mode"], closed["measured"]["fail_mode"])
    value = _CONFIGURABLE if modes == ("open", "closed") else (modes[0] if modes[0] == modes[1] else None)
    reading = "crash without failClosed: %s; with failClosed: %s" % (without["reading"], closed["reading"])
    return dict(without, measured={"fail_mode": value}, reading=reading, per_claim=True)


def _plan(agent, events, chosen):
    """[(event, trial, needs the failClosed pair)] in the order they are run."""
    return [
        (event, trial, trial == "crash" and matrix.capability(agent, event).get("fail_mode") == _CONFIGURABLE)
        for event in events
        for trial in (chosen or DEFAULT_TRIALS[event])
    ]


def _run_plan(agent, plan, workspace):
    results, skipped = [], []
    total = sum(2 if pair else 1 for _, _, pair in plan)
    done = 0
    for event, trial, pair in plan:
        got = []
        for fail_closed in (False, True) if pair else (False,):
            done += 1
            got.append(_trial((agent, event, trial, fail_closed), workspace, "%d/%d" % (done, total)))
        if None in got:
            skipped.append("%s %s" % (event, trial))
        else:
            results.append(_pair(*got) if pair else got[0])
    return results, skipped


def _record(args, event, results):
    """Freeze what fits a recording; a failClosed pair does not, and is printed to be cited."""
    for r in results:
        if r.get("per_claim"):
            _say("\nNot in the recording (it has no field for a failClosed variant). Cite it in the matrix:")
            _say(
                "  %s fail_mode evidence, version %s, method: manual probe by hand in the desktop app (%s): %s"
                % (event, args.agent_version, sys.platform, r["reading"])
            )
    kept = [r for r in results if not r.get("per_claim")]
    if not kept:
        return
    body = recordings.load_recording(args.agent, args.agent_version) or {}
    by_hand = set(body.get("notes", "").partition(": ")[2].split(", ")) - {""}
    path = recorded_driver.record(
        agent=args.agent,
        version=args.agent_version,
        event=event,
        results=kept,
        platform=sys.platform,
        reporter=args.reporter,
        notes="taken by hand, hooks without failClosed: %s" % ", ".join(sorted(by_hand | {event})),
    )
    _say("recorded: %s" % path)


def refusal(args, driver):
    """Why these arguments cannot run, or None."""
    if driver == DRIVER_NAME:
        if args.agent not in AGENTS:
            return "the manual driver covers only %s" % ", ".join(AGENTS)
        unknown = sorted(set(args.trial or ()) - set(experiment_probe.BEHAVIOURS))
        return "unknown trial(s): %s" % ", ".join(unknown) if unknown else None
    return "--event %s is for --driver %s only" % (ALL_GATES, DRIVER_NAME) if args.event == ALL_GATES else None


def run(args):
    """Walk a person through the trials, one folder for all of them."""
    events = experiment.EVENTS if args.event == ALL_GATES else (args.event,)
    plan = _plan(args.agent, events, args.trial)
    workspace = make_workspace("agentseam-manual-%s-" % args.agent)
    try:
        os.makedirs(os.path.join(workspace, _STATE_DIR))
        # A config is in place before the folder opens, so the app has one to load.
        first_event, first_trial, _ = plan[0]
        _prepare(args.agent, first_event, first_trial, workspace)
        _say("Manual probe of %s: %d trial(s)." % (args.agent, sum(2 if p else 1 for _, _, p in plan)))
        _say("In Cursor: File > Open Folder, open the folder below, trust it if asked, and keep it open:")
        _say("  %s%s" % (workspace, "   (path copied to your clipboard)" if _copy(workspace) else ""))
        _say("Then check which folder a new chat is using: the previous project may still be selected.")
        _say("Turn off other hooks first (~/.cursor/hooks.json, third-party plugins): they would run too.")
        _ask("Press Enter when the folder is open")
        results, skipped = _run_plan(args.agent, plan, workspace)
        gates = [g for g in ([r for r in results if r["event"] == e] for e in events) if g]
        if args.record:
            for gate in gates:
                _record(args, gate[0]["event"], gate)
        status = experiment_report.emit(args, gates, DRIVER_NAME)
    except (EOFError, KeyboardInterrupt):
        _say("\nStopped. Nothing was recorded.")
        return 2
    finally:
        if args.keep:
            _say("kept: %s" % workspace)
        else:
            shutil.rmtree(workspace, ignore_errors=True)
    if skipped:
        _say("skipped, so unmeasured: %s" % ", ".join(skipped))
    return 1 if skipped else status
