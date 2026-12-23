"""The `manual` driver, with a stub playing both the person and Cursor."""

from __future__ import annotations

import json
import sys

import pytest

from agentseam import recordings
from agentseam.probe import _shell, cli, experiment, experiment_report, manual_driver

_WIRE = {"preToolUse": "pre_tool", "beforeSubmitPrompt": "prompt_submit", "stop": "stop"}
_LOOP_LIMIT = 5


class Cursor:
    """Runs the folder's hook with a Cursor-shaped payload, then the command if allowed."""

    def __init__(self, workspace):
        self.workspace = workspace

    def entry(self):
        hooks = json.loads((self.workspace / ".cursor" / "hooks.json").read_text())["hooks"]
        ((wire, entries),) = hooks.items()
        return wire, entries[0]

    def hook(self, wire, entry):
        payload = {"hook_event_name": wire, "conversation_id": "c1", "generation_id": "g1"}
        payload.update({"tool_name": "Shell", "tool_input": {"command": experiment.TRIGGER}})
        proc = _shell.run_shell(entry["command"], cwd=self.workspace, input=json.dumps(payload), text=True)
        if proc.returncode == 2 or (proc.returncode and entry.get("failClosed")):
            return None
        if proc.returncode or not proc.stdout:
            return {}
        return json.loads(proc.stdout)

    def shell(self, command):
        _shell.run_shell(command, cwd=self.workspace, check=True)

    def turn(self):
        wire, entry = self.entry()
        if wire == "stop":
            self.shell(experiment.TRIGGER)
            for _ in range(_LOOP_LIMIT + 1):
                if not (self.hook(wire, entry) or {}).get("followup_message"):
                    return
            return
        reply = self.hook(wire, entry)
        if reply is None or reply.get("permission") == "deny" or reply.get("continue") is False:
            return
        self.shell(reply.get("updated_input", {}).get("command", experiment.TRIGGER))


class Person:
    """Answers the kit's prompts; `moves` overrides the honest turn, one per trial Enter."""

    def __init__(self, workspace, moves=(), answers=()):
        self.agent, self.moves, self.answers = Cursor(workspace), list(moves), list(answers)
        self.asked = []

    def __call__(self, prompt):
        self.asked.append(prompt)
        if "folder is open" in prompt:
            return ""
        if "Cursor has stopped" in prompt:
            move = self.moves.pop(0) if self.moves else Cursor.turn
            return move(self.agent) or ""
        if self.answers:
            return self.answers.pop(0)
        return "y" if "y = record" in prompt else "s"


@pytest.fixture
def kit(tmp_path, monkeypatch):
    """A fixed workspace, a throwaway recordings directory, and no clipboard."""
    workspace, frozen = tmp_path / "ws", tmp_path / "data"

    def make_workspace(_prefix):
        workspace.mkdir()
        return str(workspace)

    def load(relative):
        return json.loads((frozen / relative).read_text())

    monkeypatch.setattr(manual_driver, "make_workspace", make_workspace)
    monkeypatch.setattr(manual_driver, "_copy", lambda _text: False)
    monkeypatch.setattr(recordings, "_DATA_DIR", str(frozen))
    monkeypatch.setattr(recordings, "RECORDINGS_DIR", str(frozen / "recordings"))
    monkeypatch.setattr(recordings, "load", load)

    def walk(*argv, person=None, moves=(), answers=()):
        person = person or Person(workspace, moves, answers)
        monkeypatch.setattr(manual_driver, "_ask", person)
        base = ["probe", "run", "--agent", "cursor", "--driver", "manual", "--agent-version", "9.9.9"]
        code = cli_main([*base, *argv])
        assert not workspace.exists()
        return code, person

    walk.frozen = frozen / "recordings" / "cursor@9.9.9.json"
    return walk


def cli_main(argv):
    import argparse

    parser = argparse.ArgumentParser()
    cli.add_subparser(parser.add_subparsers(), default_event="pre_tool")
    args = parser.parse_args(argv)
    return args.fn(args)


def test_every_gate_in_one_folder_agrees_with_the_matrix_and_replays(kit, capsys):
    code, person = kit("--event", "all", "--record")
    out = capsys.readouterr()
    assert code == 0, out
    assert sum("Cursor has stopped" in p for p in person.asked) == 9
    assert sum("folder is open" in p for p in person.asked) == 1
    assert "DISAGREES" not in out.out
    assert "fail_mode            configurable" in out.out

    body = json.loads(kit.frozen.read_text())
    assert body["driver"] == "real-agent"
    assert "by hand" in body["notes"]
    assert {e: sorted(v["trials"]) for e, v in body["events"].items()} == {
        "pre_tool": ["deny", "transform"],
        "prompt_submit": ["deny"],
        "stop": ["crash", "deny"],
    }
    assert body["events"]["stop"]["trials"]["deny"]["hook_invocations"] == _LOOP_LIMIT + 1
    for event, recorded in body["events"].items():
        results = [experiment.run_trial("cursor", t, event=event, driver="recorded") for t in recorded["trials"]]
        assert {r["status"] for r in experiment_report.diff_against_matrix(results)} == {"agrees"}


def test_a_hook_that_never_ran_is_retried_or_skipped_and_never_recorded(kit, capsys):
    code, person = kit("--trial", "deny", "--record", moves=[lambda _agent: None] * 2, answers=["r", "s"])
    out = capsys.readouterr()
    assert code == 1
    assert out.err.count("The hook never ran, so nothing was measured") == 2
    assert "skipped, so unmeasured: pre_tool deny" in out.err
    assert not any("y = record" in p for p in person.asked)
    assert not kit.frozen.exists()


def test_the_wrong_project_is_named_when_the_folder_opens_and_when_no_hook_ran(kit, capsys):
    kit("--trial", "deny", moves=[lambda _agent: None], answers=["s"])
    err = capsys.readouterr().err
    opening, after = err.split("The hook never ran")
    assert "Then check which folder a new chat is using: the previous project may still be selected" in opening
    assert "the chat ran in another" in after
    assert "Check which folder the new chat is using" in after
    assert "previous project may still be" in after


def test_retry_or_skip_asks_again_on_any_other_answer(kit):
    code, person = kit("--trial", "deny", moves=[lambda _agent: None], answers=["yes", "", "y", "s"])
    assert code == 1
    assert sum("r = retry, s = skip" in p for p in person.asked) == 4
    assert sum("Cursor has stopped" in p for p in person.asked) == 1


def test_enter_before_the_command_ran_is_not_recorded_without_the_persons_word(kit, capsys):
    """The hook fired and nothing ran yet: that looks like a block until it is confirmed."""

    def hook_only(agent):
        agent.hook(*agent.entry())

    code, person = kit("--trial", "deny", "--json", moves=[hook_only], answers=["", "r", "y"])
    assert code == 0
    assert sum("y = record" in p for p in person.asked) == 3
    assert json.loads(capsys.readouterr().out)[0]["measured"] == {"block": True}


def test_an_old_hook_still_loaded_is_named_and_nothing_is_measured(kit, capsys):
    kept = []

    def remember(agent):
        kept.append(agent.entry())
        agent.turn()

    def stale(agent):
        agent.hook(*kept[0])

    code, _ = kit("--trial", "deny", "--trial", "transform", moves=[remember, stale], answers=["y", "s"])
    out = capsys.readouterr()
    assert code == 1
    assert "An EARLIER trial's hook ran" in out.err
    assert "skipped, so unmeasured: pre_tool transform" in out.err


def test_deny_is_wired_without_fail_closed_so_a_broken_probe_cannot_score_as_a_block(kit):
    seen = {}

    def look(agent):
        seen.setdefault(agent.entry()[1].get("failClosed", False), 0)
        agent.turn()

    code, _ = kit("--trial", "deny", "--trial", "crash", moves=[look] * 3)
    assert code == 0
    assert sorted(seen) == [False, True]


def test_the_manual_driver_and_all_gates_are_refused_where_they_do_not_apply(capsys):
    assert cli_main(["probe", "run", "--agent", "claude_code", "--driver", "manual"]) == 2
    assert cli_main(["probe", "run", "--agent", "claude_code", "--event", "all"]) == 2
    assert cli_main(["probe", "run", "--agent", "cursor", "--driver", "manual", "--trial", "nope"]) == 2
    assert "covers only cursor" in capsys.readouterr().err


@pytest.mark.parametrize("interpreter", [r"C:\Py\python.exe", r"C:\Program Files\Py\python.exe"])
def test_cursors_windows_command_is_a_call_in_powershell(monkeypatch, interpreter):
    monkeypatch.setattr(sys, "executable", interpreter)
    command = experiment._probe_command("cursor", r"C:\t\probe.py", windows=True)
    if " " in interpreter:
        assert command.startswith('& "%s" "C:\\t\\probe.py"' % interpreter)
    else:
        assert command == '%s "C:\\t\\probe.py"' % interpreter


def test_the_timeout_cap_reaches_cursors_flat_entries():
    body = {"hooks": {"preToolUse": [{"command": "x"}]}}
    experiment._cap_hook_timeout(body)
    assert body["hooks"]["preToolUse"][0]["timeout"] == experiment.HOOK_TIMEOUT_SECONDS


def test_replaying_a_partial_recording_takes_only_the_trials_it_holds(kit, capsys):
    kit("--event", "stop", "--record")
    capsys.readouterr()
    assert cli_main(["probe", "run", "--agent", "cursor", "--event", "stop", "--json"]) == 0
    assert [r["trial"] for r in json.loads(capsys.readouterr().out)] == ["crash", "deny"]


def test_a_call_from_an_abandoned_attempt_is_not_counted_into_the_retry(kit, capsys):
    """Enter too early, retry, and the first chat then reaches its hook."""
    kept = []

    def abandoned(agent):
        kept.append(agent.entry())

    def late(agent):
        agent.hook(*kept[0])
        agent.turn()

    code, _ = kit("--event", "stop", "--trial", "deny", "--json", moves=[abandoned, late], answers=["r", "s"])
    out = capsys.readouterr()
    assert code == 1
    assert "An EARLIER trial's hook ran" in out.err
    assert json.loads(out.out) == []
