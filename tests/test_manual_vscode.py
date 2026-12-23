"""The `manual` driver for VS Code, with a stub that answers hooks as GitHub's reference describes."""

from __future__ import annotations

import json

import pytest
from test_manual_driver import cli_main

from agentseam import recordings
from agentseam.probe import _shell, experiment, manual_driver


class Copilot:
    """Runs the folder's hook with a PascalCase-event payload; a failing preToolUse hook denies."""

    def __init__(self, workspace):
        self.workspace = workspace

    def hook(self, *, cwd=None, active=False):
        config = json.loads((self.workspace / ".github" / "hooks" / "agentseam.json").read_text())
        ((name, entries),) = config["hooks"].items()
        payload = {"hook_event_name": name, "session_id": "s", "timestamp": "t", "cwd": str(cwd or self.workspace)}
        if name == "PreToolUse":
            payload.update(tool_name="Bash", tool_input={"command": experiment.TRIGGER, "description": "d"})
        if name == "Stop":
            payload["stop_hook_active"] = active
        proc = _shell.run_shell(entries[0]["command"], cwd=self.workspace, input=json.dumps(payload), text=True)
        reply = json.loads(proc.stdout) if proc.returncode == 0 and proc.stdout else {}
        return name, proc.returncode, reply

    def shell(self, command):
        _shell.run_shell(command, cwd=self.workspace, check=True)

    def turn(self):
        name, code, reply = self.hook()
        if name == "Stop":
            self.shell(experiment.TRIGGER)
            # As witnessed on 1.151.1: a Copilot session acts on the top-level decision only.
            while reply.get("decision") == "block":
                name, code, reply = self.hook(active=True)
            return
        nested = reply.get("hookSpecificOutput", {})
        if (name == "PreToolUse" and code) or nested.get("permissionDecision") == "deny" or reply.get("decision"):
            return
        self.shell(nested.get("updatedInput", {}).get("command", experiment.TRIGGER))


@pytest.fixture
def walk(tmp_path, monkeypatch):
    workspace, frozen = tmp_path / "ws", tmp_path / "data"

    def make_workspace(_prefix):
        workspace.mkdir()
        return str(workspace)

    monkeypatch.setattr(manual_driver, "make_workspace", make_workspace)
    monkeypatch.setattr(manual_driver, "_copy", lambda _text: False)
    monkeypatch.setattr(recordings, "_DATA_DIR", str(frozen))
    monkeypatch.setattr(recordings, "RECORDINGS_DIR", str(frozen / "recordings"))
    monkeypatch.setattr(recordings, "load", lambda relative: json.loads((frozen / relative).read_text()))

    def run(*argv, moves=()):
        pending, agent = list(moves), Copilot(workspace)

        def person(prompt):
            if "VS Code has stopped" in prompt:
                (pending.pop(0) if pending else Copilot.turn)(agent)
                return ""
            return "y" if "y = record" in prompt else "s"

        monkeypatch.setattr(manual_driver, "_ask", person)
        base = ["probe", "run", "--agent", "vscode_copilot", "--driver", "manual", "--agent-version", "9.9.9"]
        return cli_main([*base, *argv])

    run.frozen = frozen / "recordings" / "vscode_copilot@9.9.9.json"
    return run


def test_seven_runs_and_a_fail_closed_pre_tool_gate_reads_stricter_than_the_row(walk, capsys):
    assert walk("--event", "all", "--record") == 0
    out = capsys.readouterr()
    assert "[7/7]" in out.err
    rows = [line.split() for line in out.out.splitlines() if line.endswith("stricter-than-claimed")]
    assert rows == [["crash", "fail_mode", "closed", "open", "stricter-than-claimed"]]
    assert "DISAGREES" not in out.out
    body = json.loads(walk.frozen.read_text())
    assert body["notes"] == "taken by hand, tester asked for Session Target Copilot: pre_tool, prompt_submit, stop"
    assert body["events"]["pre_tool"]["trials"]["transform"]["observed"] == {"runs": 0, "alt_runs": 1}
    assert body["events"]["stop"]["trials"]["deny"]["hook_invocations"] == 11  # the probe's own cap


def test_a_stop_hook_registered_twice_is_not_read_as_a_refusal(walk, capsys):
    def twice(agent):
        agent.hook()
        agent.hook()

    assert walk("--event", "stop", "--trial", "crash", "--record", moves=[twice]) == 1
    assert "it looks registered twice" in capsys.readouterr().err
    assert not walk.frozen.exists()


def test_a_command_run_in_another_folder_is_not_a_block(walk, tmp_path, capsys):
    def elsewhere(agent):
        agent.hook(cwd=tmp_path)

    assert walk("--trial", "deny", moves=[elsewhere]) == 1
    assert "not in the folder above" in capsys.readouterr().err


def test_a_probe_that_dies_before_answering_is_not_a_block(walk, capsys):
    """A failing preToolUse hook denies there, so a broken probe would look like an honoured deny."""

    def broken(agent):
        (probe,) = agent.workspace.glob(".agentseam/pre_tool-deny/probe.py")
        probe.write_text(probe.read_text().replace("adapter = adapters.get(AGENT)", "raise SystemExit(1)"))
        agent.turn()

    assert walk("--trial", "deny", moves=[broken]) == 1
    assert "failed before it could answer" in capsys.readouterr().err


def test_a_missing_hook_is_first_read_as_an_early_enter(walk, capsys):
    assert walk("--trial", "deny", moves=[lambda _agent: None]) == 1
    err = capsys.readouterr().err
    assert "Most likely it had not finished yet: wait" in err
    assert "git init" not in err


def test_an_uncontinued_stop_asks_whether_the_agent_has_been_quiet(walk, capsys):
    assert walk("--event", "stop", "--trial", "crash") == 0
    assert "only if it has been quiet for several seconds" in capsys.readouterr().err


def test_a_follow_up_that_lands_during_the_answer_is_not_recorded(walk, monkeypatch, capsys):
    seen = []

    def confirmed(_app, *, uncontinued):
        if not seen:
            return "s"
        seen.pop().hook(active=True)
        return "y"

    def once(agent):
        seen.append(agent)
        agent.hook()

    monkeypatch.setattr(manual_driver, "_confirmed", confirmed)
    assert walk("--event", "stop", "--trial", "deny", moves=[once]) == 1
    assert "The hook ran again while you were answering" in capsys.readouterr().err
