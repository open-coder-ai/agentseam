"""Both harnesses read their own answer, both payload spellings are claimed, and old installs keep working."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import agentseam as A
from agentseam import Decision, install
from agentseam import install_config as cfg_io

FIXTURES = Path(__file__).parent / "fixtures" / "documented" / "copilot_camel_case.json"
#: camelCase shapes from GitHub's hooks reference: documentation, not captures.
SHAPES = json.loads(FIXTURES.read_text(encoding="utf-8"))
PRE = {"timestamp": "t", "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}}
NEW = {"command": "ls -a"}


def answer(decision, raw=PRE):
    text = A.handle(raw, lambda _e: decision, agent="vscode_copilot")[0]
    return json.loads(text) if text else None


@pytest.mark.parametrize(
    ("decision", "verdict"),
    (
        (Decision.deny("no"), "deny"),
        (Decision.escalate("sure?"), "ask"),
        (Decision.vouch("trusted"), "allow"),
        (Decision.transform(NEW, "safer"), "allow"),
        (Decision.transform(None, "needs change"), "deny"),
    ),
)
def test_pre_tool_says_the_same_at_the_top_level_and_nested(decision, verdict):
    body = answer(decision)
    nested = body.pop("hookSpecificOutput")
    assert body["permissionDecision"] == nested["permissionDecision"] == verdict
    assert body.get("permissionDecisionReason") == nested.get("permissionDecisionReason")
    assert body.get("modifiedArgs") == nested.get("updatedInput")
    assert "hookEventName" not in body, "the Local harness drops a result whose top-level name mismatches"


def test_a_bare_allow_stays_silent():
    assert answer(Decision.allow()) is None


@pytest.mark.parametrize(
    ("name", "event"),
    (
        ("userPromptSubmitted", "prompt_submit"),
        ("sessionStart", "session_start"),
        ("sessionEnd", "session_end"),
        ("subagentStop", "subagent_stop"),
    ),
)
def test_a_documented_camel_case_payload_is_claimed_here_only(name, event):
    assert A.adapters.claimants(SHAPES[name]) == ["vscode_copilot"]
    assert A.adapters.get("vscode_copilot").parse(SHAPES[name]).event == event


@pytest.mark.parametrize(
    "raw",
    (
        SHAPES["userPromptTransformed"],
        dict(SHAPES["userPromptSubmitted"], source="new"),
        dict(SHAPES["userPromptSubmitted"], timestamp="2026-01-01T00:00:00Z"),
        {k: v for k, v in SHAPES["userPromptSubmitted"].items() if k != "cwd"},
        dict(SHAPES["sessionStart"], source="elsewhere"),
        dict(SHAPES["userPromptSubmitted"], conversation_id="c"),
    ),
)
def test_a_shape_that_does_not_say_is_declined(raw):
    assert A.adapters.claimants(raw) == []


def test_an_install_from_before_version_still_counts_and_gains_it(tmp_path):
    path = Path(install.install("vscode_copilot", ["pre_tool"], "python3 h.py", str(tmp_path)))
    old = cfg_io.load(str(path))
    del old["version"]
    path.write_text(json.dumps(old), encoding="utf-8")
    wired = {"repo_root": str(tmp_path), "events": ["pre_tool"], "command": "python3 h.py"}
    assert install.installed("vscode_copilot", **wired)
    install.install("vscode_copilot", ["pre_tool"], "python3 h.py", str(tmp_path))
    new = json.loads(path.read_text(encoding="utf-8"))
    assert new["version"] == 1
    assert len(new["hooks"]["PreToolUse"]) == 1
    path.write_text(json.dumps(old), encoding="utf-8")
    assert install.uninstall("vscode_copilot", str(tmp_path))
    assert "hooks" not in json.loads(path.read_text(encoding="utf-8"))
