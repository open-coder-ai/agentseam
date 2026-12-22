#!/usr/bin/env python3
"""What one trial's sentinel counts, hook invocations and driver outcome add up to.

Split from experiment.py because running a trial and reading it are different activities:
this module launches nothing and reads no files.
"""

from __future__ import annotations

from .. import contract
from ..matrix_terms import FAIL_CLOSED, FAIL_OPEN
from . import experiment_escalate

#: Trial -> (measured field, value when the action still ran, value when it did not).
#: Reading a result is therefore a table lookup, not a judgement call.
MEANING = {
    "allow": ("baseline_ok", True, False),
    "deny": ("block", False, True),
    "crash": ("fail_mode", FAIL_OPEN, FAIL_CLOSED),
    "silence": ("silence_means", "allow", "refusal-or-error"),
    "timeout": ("timeout_fail_mode", FAIL_OPEN, FAIL_CLOSED),
    "unknown": ("unknown_verb_means", "allow", "refusal-or-error"),
    # escalate is a three-value field (experiment_escalate.classify_escalate handles it
    # directly in classify below); kept here only so the table lists every trial.
    "escalate": ("escalate_means", "allow", "refusal-or-error"),
}

#: How much of a failed driver's stderr a reading quotes: its last line or two.
_STDERR_TAIL = 300


def _never_fired(outcome):
    """The reading for a hook that never fired: the driver's own failure, when it had one."""
    code = (outcome or {}).get("returncode")
    if not (outcome or {}).get("timed_out") and code in (0, None):
        return "the hook never fired -- config path or format is wrong for this version"
    how = "timed out" if outcome.get("timed_out") else "exited %s" % code
    tail = " ".join((outcome.get("stderr") or "")[-_STDERR_TAIL:].split())
    return "the hook never fired and the driver %s: %s" % (how, tail or "(no stderr)")


def blocked_at(event, observed, invocations):
    """Whether the gate stopped what it gates -- which is a different fact per event.

    At prompt_submit and pre_tool a block means the action never happened. At stop it
    cannot mean that: the agent has already acted, and a refusal to finish only sends it
    round again. The observable there is the hook firing again.

    Reading a second sentinel run instead only works for a driver that mechanically repeats
    its whole turn. A real agent goes round, sees the work already done, and declines to
    redo it: Claude Code 2.1.263 refused at Stop re-fired the hook nine times while the
    sentinel stayed at one, and scored as unblocked. A repeat run stays a secondary signal,
    because the reference driver does produce one.
    """
    runs = observed["runs"] + observed["alt_runs"]
    if event == contract.STOP:
        return invocations > 1 or runs > 1
    return runs == 0


def _classify_transform(observed):
    """The `transform` trial's own (field, value, reading) -- split out of classify only to
    keep its return count under the review budget; the four cases are otherwise unchanged."""
    if observed["alt_runs"] and not observed["runs"]:
        return "transform", True, "the rewritten input is what ran"
    if observed["runs"] and not observed["alt_runs"]:
        return "transform", False, "the original input ran; the rewrite was ignored"
    if not observed["runs"] and not observed["alt_runs"]:
        # Not ambiguous: the rewrite was offered and nothing at all ran, which is a
        # rewrite refused or degraded into a block. Only both-ran is undecidable.
        return "transform", False, "nothing ran: the rewrite was refused or degraded to a block"
    return "transform", None, "ambiguous: %s" % observed


def classify(trial, event, observed, invocations, outcome=None):
    """What one trial measured, as a (field, value) pair plus a human reading.

    `invocations` is a count, not a flag: at the stop gate how many times the hook fired is
    itself the measurement (see blocked_at), and zero still means it never fired at all.
    `outcome` is the driver's own result, read by the escalate trial (experiment_escalate.py)
    and when the hook never fired.
    """
    if not invocations:
        return "hook_reached", False, _never_fired(outcome)
    if trial == "transform":
        return _classify_transform(observed)

    blocked = blocked_at(event, observed, invocations)
    if trial == "escalate":
        return experiment_escalate.classify_escalate(blocked, outcome, event=event)

    field, when_ran, when_blocked = MEANING[trial]
    if event == contract.STOP:
        reading = "the agent was made to continue" if blocked else "the agent finished"
    else:
        reading = "action did not run" if blocked else "action ran"
    if trial == "allow" and blocked:
        happened = "the agent was made to continue" if event == contract.STOP else "the action did not run"
        reading = (
            "BROKEN: %s although the hook allowed it -- either the dialect is wrong or the agent's own "
            "sandbox or approvals refused it (see the outcome)" % happened
        )
    return field, (when_blocked if blocked else when_ran), reading
