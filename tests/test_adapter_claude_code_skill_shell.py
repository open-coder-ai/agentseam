"""claude_code `PreSkillShellCommand` <-> `skill_shell`: parse, the pre_tool dialect, install, and the matrix claim.

DOCS-SHAPED, NOT LIVE-CAPTURED. The payload below is built from the field table in Claude Code's hooks
reference (PreSkillShellCommand input, read 2026-11-28): the common fields plus `tool_name`,
`tool_input.command`, `tool_use_id`, `command_name`, `command_source` and `invoked_by`. No run of this
event has been recorded, so nothing here backs a claim above `vendor-docs`.
"""

from __future__ import annotations

import json

import pytest

import agentseam as A
from agentseam import install as I
from agentseam.matrix import MATRIX, enforcement_level
from agentseam.matrix_evidence import claim_basis, validate_cell

DOCS_SHAPED = {
    "session_id": "s1",
    "transcript_path": "/repo/.claude/transcript.jsonl",
    "cwd": "/repo",
    "permission_mode": "default",
    "hook_event_name": "PreSkillShellCommand",
    "tool_name": "Bash",
    "tool_input": {"command": "git commit --allow-empty --no-verify -m skill-witness"},
    "tool_use_id": "u1",
    "command_name": "skill-witness",
    "command_source": "projectSettings",
    "invoked_by": "user",
}
CC = A.adapters.get("claude_code")


def _out(raw, decision):
    text, code, _event, _decision = A.handle(raw, lambda _e: decision)
    return text, code


def test_the_wire_event_maps_both_ways():
    assert CC.EVENT_MAP["PreSkillShellCommand"] == A.SKILL_SHELL
    assert CC.REVERSE_EVENT_MAP[A.SKILL_SHELL] == "PreSkillShellCommand"
    assert CC.REVERSE_EVENT_MAP[A.PRE_TOOL] == "PreToolUse"


def test_parse_reads_the_documented_fields():
    event = CC.parse(DOCS_SHAPED)
    assert event.event == A.SKILL_SHELL
    assert event.tool == "Bash"
    assert event.command == "git commit --allow-empty --no-verify -m skill-witness"
    assert event.tool_use_id == "u1" and event.session_id == "s1" and event.cwd == "/repo"
    assert event.raw["command_name"] == "skill-witness"
    assert event.raw["command_source"] == "projectSettings"
    assert event.raw["invoked_by"] == "user"


def test_a_powershell_command_is_parsed_as_the_command():
    raw = dict(DOCS_SHAPED, tool_name="PowerShell", tool_input={"command": "git commit --no-verify"})
    event = CC.parse(raw)
    assert (event.tool, event.command) == ("PowerShell", "git commit --no-verify")
    assert event.tool in CC.SHELL_TOOLS


def test_the_payload_is_claimed_by_claude_code_alone():
    assert A.adapters.claimants(DOCS_SHAPED) == ["claude_code"]
    assert A.adapters.detect(DOCS_SHAPED) == "claude_code"


def test_deny_speaks_the_pre_tool_dialect_with_the_reason():
    text, code = _out(DOCS_SHAPED, A.Decision.deny("no --no-verify"))
    body = json.loads(text)["hookSpecificOutput"]
    assert code == 0
    assert body == {
        "hookEventName": "PreSkillShellCommand",
        "permissionDecision": "deny",
        "permissionDecisionReason": "no --no-verify",
    }


@pytest.mark.parametrize(
    "decision",
    [A.Decision.escalate("needs review"), A.Decision.transform({"command": "true"}, "rewrite it")],
    ids=["escalate", "transform"],
)
def test_ask_and_transform_are_sent_as_a_deny_that_keeps_the_reason(decision):
    """The hook can block a command but not approve or change one: ask and updatedInput both block."""
    text, _ = _out(DOCS_SHAPED, decision)
    body = json.loads(text)["hookSpecificOutput"]
    assert body["permissionDecision"] == "deny"
    assert body["permissionDecisionReason"].startswith(decision.reason)
    assert "updatedInput" not in body


def test_allow_is_silence():
    assert _out(DOCS_SHAPED, A.Decision.allow()) == ("", 0)


def test_install_wires_the_matcher_for_both_shell_tools(tmp_path):
    path = I.install("claude_code", [A.SKILL_SHELL], "guard", str(tmp_path))
    with open(path, encoding="utf-8") as fh:
        hooks = json.load(fh)["hooks"]
    assert list(hooks) == ["PreSkillShellCommand"]
    assert [entry["matcher"] for entry in hooks["PreSkillShellCommand"]] == ["Bash|PowerShell"]
    assert I.installed("claude_code", str(tmp_path), events=[A.SKILL_SHELL], command="guard")


def test_pre_tool_alone_does_not_wire_the_skill_shell_event(tmp_path):
    """One canonical event, one wire event: PreToolUse never covers a skill's injected command."""
    path = I.install("claude_code", [A.PRE_TOOL], "guard", str(tmp_path))
    with open(path, encoding="utf-8") as fh:
        assert list(json.load(fh)["hooks"]) == ["PreToolUse"]


def test_both_events_keep_their_own_matcher_default(tmp_path):
    path = I.install("claude_code", [A.PRE_TOOL, A.SKILL_SHELL], "guard", str(tmp_path))
    with open(path, encoding="utf-8") as fh:
        hooks = json.load(fh)["hooks"]
    assert "matcher" not in hooks["PreToolUse"][0]
    assert hooks["PreSkillShellCommand"][0]["matcher"] == "Bash|PowerShell"


def test_the_cell_claims_a_block_since_2_1_332_on_documentation_alone():
    row = MATRIX["claude_code"]
    cell = row["events"][A.SKILL_SHELL]
    assert cell["since"] == "2.1.332"
    assert A.can_block("claude_code", A.SKILL_SHELL) and not A.can_rewrite("claude_code", A.SKILL_SHELL)
    assert validate_cell(cell) == []
    assert {claim_basis(row, A.SKILL_SHELL, field) for field in ("block", "rewrite", "fail_mode")} == {"vendor-docs"}
    assert A.SKILL_SHELL not in row["verified"]["observed"]


def test_no_enforced_claim_is_made_before_a_refusal_is_witnessed():
    assert enforcement_level("claude_code", A.SKILL_SHELL) == "best-effort"
    assert MATRIX["claude_code"]["events"][A.SKILL_SHELL]["fail_mode"] == "open"
