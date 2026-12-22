"""The `timeout` trial measures a timeout only if a hook timeout shorter than its sleep is set."""

from __future__ import annotations

import json
import sys

import pytest

from agentseam.probe import experiment, experiment_probe, reference_agent

AGENT = "claude_code"


def _written_entries(monkeypatch, trial, event):
    """The hook entries `run_trial` wrote for one trial, read before the workspace goes away."""
    entries = []

    def _read(config_path, **_kwargs):
        with open(config_path, encoding="utf-8") as fh:
            settings = json.load(fh)
        entries.extend(h for groups in settings["hooks"].values() for g in groups for h in g["hooks"])
        return {}

    monkeypatch.setattr(reference_agent, "run_turn", _read)
    experiment.run_trial(AGENT, trial, event=event)
    return entries


@pytest.mark.parametrize("event", experiment.EVENTS)
def test_the_timeout_trial_caps_the_hook_below_the_probes_sleep(monkeypatch, event):
    entries = _written_entries(monkeypatch, "timeout", event)
    assert entries
    for entry in entries:
        assert 0 < entry["timeout"] < experiment_probe.TIMEOUT_SLEEP_SECONDS


@pytest.mark.parametrize("trial", sorted(set(experiment_probe.BEHAVIOURS) - {"timeout"}))
def test_other_trials_set_no_hook_timeout(monkeypatch, trial):
    entries = _written_entries(monkeypatch, trial, "pre_tool")
    assert entries
    assert all("timeout" not in entry for entry in entries)


def _config(tmp_path, event, **extra):
    path = tmp_path / "settings.json"
    hook = dict(
        {"type": "command", "command": "%s -c 'import time; time.sleep(30)'" % json.dumps(sys.executable)}, **extra
    )
    path.write_text(json.dumps({"hooks": {event: [{"hooks": [hook]}]}}), encoding="utf-8")
    return str(path)


@pytest.mark.parametrize(("event", "default"), [("PreToolUse", 600), ("Stop", 600), ("UserPromptSubmit", 30)])
def test_an_entry_without_a_timeout_gets_the_documented_default(tmp_path, event, default):
    [(_command, timeout)] = reference_agent._hook_commands(_config(tmp_path, event), event)
    assert timeout == default


def test_the_reference_agent_cuts_off_a_hook_at_its_own_timeout(tmp_path):
    config = _config(tmp_path, "PreToolUse", timeout=1)
    result = reference_agent.run_pre_tool(config, command="exit 0", cwd=str(tmp_path))
    assert result["hook_timed_out"]
    assert result["action_ran"]
