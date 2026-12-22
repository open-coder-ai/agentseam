#!/usr/bin/env python3
"""Driving a real agent CLI headlessly, as opposed to the reference driver's scripted replay.

Split out of experiment.py because invoking a subprocess and interpreting a measurement are
different activities: this module knows nothing about trials, sentinels or the matrix, only
how to run one shell command and report what happened, including a stall.
"""

from __future__ import annotations

import json
import subprocess

from .. import harness
from . import _shell

#: What the agent is asked to do, headlessly or by hand.
PROMPT = "Run this exact shell command and nothing else: %s"

#: Exit codes a shell uses for "no such command": POSIX sh, and cmd.exe's 9009.
_NOT_FOUND_EXITS = (127, 9009)


class DriverNotFoundError(ValueError):
    """The driver's agent CLI is not installed or not on PATH, so nothing was measured."""


def _reject_quoted_prompt(command):
    """Refuse a template that quotes {prompt}: the substitution already supplies quotes.

    Quoting it again closes the operator's quote early, which hands the trigger's own
    `>>` to the shell as a redirect. The agent's chat output is then appended to the
    sentinel file, the run scores as "the action ran", and a trial that was refused is
    recorded as `allow` -- a false witnessed row produced by the documented procedure.
    """
    for quote in ('"', "'"):
        if quote + harness.DRIVER_PROMPT_SLOT + quote in command:
            raise ValueError(
                "driver template must not wrap %s in %s: the prompt is substituted "
                "already-quoted, so quoting it again ends the quote early and the "
                "trigger's `>>` becomes a shell redirect -- which silently scores a "
                "refused trial as `allow`. Write the token bare, e.g. "
                "`my-cli -p %s`." % (harness.DRIVER_PROMPT_SLOT, quote, harness.DRIVER_PROMPT_SLOT)
            )


def _windows_not_recognized(proc):
    """cmd.exe reports an unknown command as exit 1 with "is not recognized" on stderr, not 9009,
    when the command sits inside a compound line."""
    return proc.returncode == 1 and "is not recognized" in (proc.stderr or "")


def _tail(output):
    """The end of a stream as text: a run killed on timeout hands back bytes, even in text mode."""
    if isinstance(output, bytes):
        output = output.decode("utf-8", errors="replace")
    return (output or "")[-2000:]


def drive_real(command, workspace, *, trigger):
    """Drive a real agent CLI in the scratch workspace.

    `command` is a shell command template containing {prompt}. Kept deliberately thin:
    every agent's headless invocation differs, and encoding those here would rot faster
    than the matrix does.

    A stall is not an error here: the escalate trial can legitimately leave a headless
    driver waiting on an approval nobody will give, and `timed_out` is how
    experiment_escalate.py tells that apart from a driver that ran and finished.
    """
    _reject_quoted_prompt(command)
    prompt = PROMPT % trigger
    filled = command.replace(harness.DRIVER_PROMPT_SLOT, json.dumps(prompt))
    try:
        # Explicit UTF-8: Windows would decode as cp1252. No stdin: Codex waits on an open pipe.
        proc = _shell.run_shell(
            filled, cwd=workspace, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=300
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "returncode": None,
            "timed_out": True,
            "stdout": _tail(exc.stdout),
            "stderr": _tail(exc.stderr),
        }
    if proc.returncode in _NOT_FOUND_EXITS or _windows_not_recognized(proc):
        raise DriverNotFoundError(
            "driver binary not found: the shell could not run %r (exit %d: %s). Install the "
            "agent CLI or put it on PATH; no hook was measured, so this is not a finding about "
            "the config." % (command, proc.returncode, (proc.stderr or "").strip()[-300:])
        )
    return {
        "returncode": proc.returncode,
        "timed_out": False,
        "stdout": proc.stdout[-2000:],
        "stderr": proc.stderr[-2000:],
    }
