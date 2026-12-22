"""What the first Codex CLI witness run broke: each test is one way the kit misread a run."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from agentseam import harness
from agentseam.probe import experiment, experiment_driver, experiment_escalate, experiment_probe

UTF16 = b"\xff\xfe" + "ok\r\n".encode("utf-16-le")


@pytest.mark.parametrize(
    ("data", "lines"),
    [
        (UTF16, 1),
        (UTF16 + "ok\r\n".encode("utf-16-le"), 2),
        (UTF16 + b"ok\r\n", 2),
        (b"ok\r\n" + "ok\r\n".encode("utf-16-le"), 2),
        (b"\xef\xbb\xbfok\r\n", 1),
        (b"ok\n\nok\n", 2),
        (b"\xff\xfe", 0),
    ],
)
def test_the_sentinel_is_counted_whatever_shell_wrote_it(tmp_path, data, lines):
    (tmp_path / experiment.SENTINEL).write_bytes(data)
    assert experiment._count(str(tmp_path), experiment.SENTINEL) == lines


def _probe_replies(tmp_path, event, calls):
    """Run a real `deny` probe `calls` times; what it wrote on each."""
    probe = tmp_path / "probe.py"
    probe.write_text(
        experiment_probe.render(
            "deny",
            str(tmp_path),
            agent="codex_cli",
            src_dir=experiment._PACKAGE_ROOT,
            trigger_alt="x",
        ),
        encoding="utf-8",
    )
    name = {"stop": "Stop", "pre_tool": "PreToolUse"}[event]
    payload = json.dumps({"hook_event_name": name, "turn_id": "t", "session_id": "s", "tool_name": "Bash"})
    return [
        subprocess.run([sys.executable, str(probe)], input=payload, capture_output=True, text=True, check=True).stdout
        for _ in range(calls)
    ]


def test_the_stop_probe_goes_silent_after_the_cap(tmp_path):
    replies = _probe_replies(tmp_path, "stop", experiment_probe.STOP_REFUSAL_CAP + 1)
    assert all(replies[:-1])
    assert replies[-1] == ""


def test_the_cap_does_not_cut_off_claude_codes_own_nine_refusals():
    assert experiment_probe.STOP_REFUSAL_CAP > 9


def test_a_retried_tool_call_is_refused_every_time(tmp_path):
    assert all(_probe_replies(tmp_path, "pre_tool", experiment_probe.STOP_REFUSAL_CAP + 2))


def test_codexs_timeout_trial_caps_the_hook(monkeypatch):
    entries = []

    def _drive(_command, workspace, **_kwargs):
        with open("%s/.codex/hooks.json" % workspace, encoding="utf-8") as fh:
            body = json.load(fh)
        entries.extend(h for groups in body["hooks"].values() for g in groups for h in g["hooks"])
        return {}

    monkeypatch.setattr(experiment_driver, "drive_real", _drive)
    experiment.run_trial("codex_cli", "timeout", driver="stub {prompt}")
    assert entries
    assert all(0 < e["timeout"] < experiment_probe.TIMEOUT_SLEEP_SECONDS for e in entries)


def test_the_driver_reads_utf8_and_gives_no_stdin(tmp_path, monkeypatch):
    seen = {}

    def _run(_command, **kwargs):
        seen.update(kwargs)
        return subprocess.CompletedProcess("x", 0, stdout="", stderr="")

    monkeypatch.setattr(experiment_driver._shell, "run_shell", _run)
    experiment_driver.drive_real("cli {prompt}", str(tmp_path), trigger="echo ok")
    assert (seen["encoding"], seen["errors"], seen["stdin"]) == ("utf-8", "replace", subprocess.DEVNULL)


def test_a_timed_out_run_with_bytes_output_is_still_json(tmp_path, monkeypatch):
    def _run(command, **_kwargs):
        raise subprocess.TimeoutExpired(command, 1, output=b"out \xff", stderr=b"err")

    monkeypatch.setattr(experiment_driver._shell, "run_shell", _run)
    outcome = experiment_driver.drive_real("cli {prompt}", str(tmp_path), trigger="echo ok")
    assert json.loads(json.dumps(outcome))["stderr"] == "err"
    assert outcome["stdout"] == "out \ufffd"


def test_harness_driver_uses_the_probe_argv_and_nothing_else_does():
    flags = {"--skip-git-repo-check", "--trust", "--dangerously-bypass-hook-trust"}
    assert flags <= set(harness.driver_command("codex_cli").split())
    assert not flags & set(harness.argv("codex_cli", "p"))
    assert harness.driver_command("codex_cli", model="m").startswith("codex exec -m m --sandbox")


def test_every_probe_argv_carries_the_prompt():
    for name, record in harness.HARNESS.items():
        if "probe_argv" in record:
            assert harness.PROMPT_PLACEHOLDER in record["probe_argv"], name


@pytest.mark.parametrize("outcome", [{"returncode": 1}, {"returncode": None, "timed_out": True}])
def test_a_hook_that_never_fired_under_a_failed_driver_says_why(outcome):
    outcome["stderr"] = "Not inside a trusted directory"
    field, value, reading = experiment._classify("allow", "pre_tool", {"runs": 0, "alt_runs": 0}, 0, outcome)
    assert (field, value) == ("hook_reached", False)
    assert "Not inside a trusted directory" in reading
    assert ("exited 1" in reading) or ("timed out" in reading)


def test_a_hook_that_never_fired_under_a_clean_driver_blames_the_config():
    reading = experiment._classify("allow", "pre_tool", {"runs": 1, "alt_runs": 0}, 0, {"returncode": 0})[2]
    assert "config path or format" in reading


@pytest.mark.parametrize("code", [0, 1])
def test_escalate_at_stop_with_a_finished_driver_was_not_prompted(code):
    outcome = {"returncode": code, "timed_out": False}
    _field, value, reading = experiment_escalate.classify_escalate(True, outcome, event="stop")
    assert value == "refusal-or-error"
    assert "continue" in reading
