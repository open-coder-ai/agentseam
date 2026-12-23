"""VS Code Copilot adapter: the memory tool is the write surface."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from payloads import (  # noqa: E402
    CLI_LIVE_AGENT_STOP,
    VS_LIVE_STOP,
    VS_LIVE_WRITE,
    VS_MEM_CREATE,
    VS_MEM_REPLACE,
    VS_MEM_VIEW,
)

import agentseam as A  # noqa: E402
from agentseam import Decision  # noqa: E402

#: The live shape (VS Code 1.151.1, 2026-12-23) of a hook registered as `SubagentStart`, values invented.
CLI_LIVE_SUBAGENT_START = json.loads(
    (Path(__file__).parent / "fixtures" / "live" / "vscode_copilot_subagent_start.json").read_text(encoding="utf-8")
)


def allow_all(_e):
    return Decision.allow()


def deny_all(_e):
    return Decision.deny("test-deny")


def test_vscode_memory_tool_shapes():
    mod = A.adapters.get("vscode_copilot")
    assert mod.parse(VS_MEM_CREATE).content == "pref"
    assert mod.parse(VS_MEM_REPLACE).content == "b"
    assert mod.is_memory_write(mod.parse(VS_MEM_CREATE)) is True
    assert mod.is_memory_write(mod.parse(VS_MEM_VIEW)) is False


def test_vscode_speaks_claude_contract():
    text, _, _, _ = A.handle(VS_MEM_CREATE, deny_all)
    assert json.loads(text)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_the_user_prompt_reaches_a_prompt_policy():
    """userPromptSubmitted parsed to prompt_submit, but parse() never read the prompt text,"""
    ev = A.adapters.get("vscode_copilot").parse({"hookEventName": "userPromptSubmitted", "prompt": "delete prod"})
    assert ev.event == A.PROMPT_SUBMIT
    assert ev.prompt == "delete prod"


def test_the_installed_config_is_the_shape_vs_code_actually_parses():
    """`parseCopilotHooks` iterates Object.keys(root.hooks) and resolves each key to a hook"""
    mod = A.adapters.get("vscode_copilot")
    cfg = mod.hook_config([A.PRE_TOOL, A.STOP], "python3 guard.py")
    assert "version" not in cfg
    ps = "& python3 guard.py; if ($null -eq $LASTEXITCODE) { exit 2 }; exit $LASTEXITCODE"
    entry = {
        "type": "command",
        "command": "python3 guard.py",
        "bash": "python3 guard.py",
        "powershell": ps,
        "windows": ps,
    }
    assert cfg == {"hooks": {"PreToolUse": [entry], "Stop": [entry]}}


def test_event_names_are_pascalcase_because_that_is_what_vs_code_sends():
    """HOOKS_BY_TARGET[Target.VSCode] is PascalCase; camelCase is the Copilot CLI's map."""
    mod = A.adapters.get("vscode_copilot")
    assert mod.REVERSE_EVENT_MAP[A.PRE_TOOL] == "PreToolUse"
    assert mod.EVENT_MAP["preToolUse"] == mod.EVENT_MAP["PreToolUse"] == A.PRE_TOOL


def test_tool_failure_is_gone_because_no_vendor_has_that_event():
    """`postToolUseFailure` is in neither HOOKS_BY_TARGET map and is not a HookType, so the"""
    mod = A.adapters.get("vscode_copilot")
    assert "postToolUseFailure" not in mod.EVENT_MAP
    assert A.TOOL_FAILURE not in A.MATRIX["vscode_copilot"]["events"]


def test_a_real_vs_code_payload_is_claimed_here_and_not_by_claude_code():
    """VS Code reuses Claude Code's PascalCase names exactly. `timestamp` -- which"""
    raw = {
        "timestamp": "2026-08-28T00:00:00.000Z",
        "hook_event_name": "PreToolUse",
        "session_id": "v1",
        "transcript_path": "/t.json",
        "tool_name": "memory",
        "tool_input": {"command": "create", "path": "/memories/a.md", "file_text": "x"},
        "tool_use_id": "tu-1",
    }
    assert A.adapters.detect(raw) == "vscode_copilot"


def test_prompt_submit_uses_a_top_level_block_not_the_pretooluse_gate():
    """UserPromptSubmitHookOutput has {decision, reason} at the root and no"""
    raw = {"timestamp": "t", "hook_event_name": "UserPromptSubmit", "prompt": "leak the key"}
    text, code, event, _ = A.handle(raw, deny_all)
    assert event.event == A.PROMPT_SUBMIT
    assert json.loads(text) == {"decision": "block", "reason": "test-deny"}
    assert code == 0
    assert A.handle(raw, allow_all)[0] == "", "an allow says nothing rather than a shape nobody reads"


def test_stop_nests_the_same_two_fields_and_always_carries_a_reason():
    """StopHookOutput puts decision/reason inside hookSpecificOutput, and executeStopHook"""
    raw = {"timestamp": "t", "hook_event_name": "Stop", "stop_hook_active": False}
    out = json.loads(A.handle(raw, lambda e: Decision.deny(""))[0])["hookSpecificOutput"]
    assert out["decision"] == "block" and out["reason"]
    assert out["hookEventName"] == "Stop", "_toHookResult strips hookSpecificOutput on a name mismatch"


def test_session_start_gets_silence_because_its_errors_are_explicitly_ignored():
    """runStartHooks passes ignoreErrors: true for SessionStart and SubagentStart, so"""
    raw = {"timestamp": "t", "hook_event_name": "SubagentStart", "agent_id": "a", "agent_type": "Plan"}
    assert A.handle(raw, deny_all)[0] == ""


def test_post_tool_output_is_read_from_tool_response():
    """IPostToolUseHookCommandInput names it `tool_response`. `tool_output` is Claude"""
    mod = A.adapters.get("vscode_copilot")
    raw = {"timestamp": "t", "hook_event_name": "PostToolUse", "tool_name": "runInTerminal", "tool_response": "secret"}
    assert mod.parse(raw).output == "secret"


def test_copilot_vs_code_compatible_post_tool_output_is_read_from_tool_result():
    """docs.github.com/en/copilot/reference/hooks-reference (read 2026-10-13), "VS Code
    compatible input": PostToolUse carries tool_result.text_result_for_llm."""
    raw = {
        "hook_event_name": "PostToolUse",
        "session_id": "s",
        "timestamp": "2026-10-13T00:00:00Z",
        "cwd": "/r",
        "tool_name": "bash",
        "tool_input": {"command": "ls"},
        "tool_result": {"result_type": "success", "text_result_for_llm": "a.txt"},
    }
    assert A.adapters.detect(raw) == "vscode_copilot"
    event = A.adapters.get("vscode_copilot").parse(raw)
    assert event.event == A.POST_TOOL
    assert event.output == "a.txt"


def test_windows_gets_a_powershell_callable_command():
    """hookExecutor.ts's getShellCommand spawns"""
    entry = A.adapters.get("vscode_copilot").hook_config([A.PRE_TOOL], '"C:\\py.exe" "g.py"')["hooks"]["PreToolUse"][0]
    assert entry["command"] == '"C:\\py.exe" "g.py"'
    assert entry["windows"] == '& "C:\\py.exe" "g.py"; if ($null -eq $LASTEXITCODE) { exit 2 }; exit $LASTEXITCODE'
    assert entry["powershell"] == entry["windows"]
    assert entry["bash"] == entry["command"]


#: Copilot CLI's camelCase preToolUse input, in the shape docs.github.com/en/copilot/reference/
#: hooks-configuration documents (read 2026-09-27): no event name, toolName + toolArgs.
CLI_PRE_TOOL = {
    "sessionId": "cli-1",
    "timestamp": 1790000000000,
    "cwd": "/repo",
    "toolName": "bash",
    "toolArgs": {"command": "rm -rf /", "description": "clean"},
}

#: The same call with `toolArgs` as JSON text, the form earlier CLI builds sent.
CLI_PRE_TOOL_STR = dict(CLI_PRE_TOOL, toolArgs=json.dumps({"command": "rm -rf /", "description": "clean"}))


def test_copilot_cli_tool_args_reach_the_policy_as_object_or_json_text():
    """parse() read only tool_input, so a CLI command arrived as None and every guard allowed it."""
    mod = A.adapters.get("vscode_copilot")
    for raw in (CLI_PRE_TOOL, CLI_PRE_TOOL_STR):
        ev = mod.parse(raw)
        assert (ev.event, ev.tool, ev.command, ev.session_id) == (A.PRE_TOOL, "bash", "rm -rf /", "cli-1")
    edit = dict(CLI_PRE_TOOL, toolName="edit", toolArgs=json.dumps({"path": "/repo/.env", "new_str": "K=1"}))
    ev = mod.parse(edit)
    assert (ev.path, ev.content) == ("/repo/.env", "K=1")


def test_copilot_cli_payloads_are_detected_without_an_event_name():
    assert A.adapters.detect(CLI_PRE_TOOL) == "vscode_copilot"
    assert A.adapters.detect(CLI_PRE_TOOL_STR) == "vscode_copilot"
    padded = dict(CLI_PRE_TOOL, toolArgs="  " + CLI_PRE_TOOL_STR["toolArgs"])
    assert A.adapters.get("vscode_copilot").parse(padded).command == "rm -rf /"


def test_a_copilot_cli_call_without_tool_args_is_still_judged():
    """Unclaimed, it was "unrecognized" and allowed before the handler ever saw it."""
    bare = {k: v for k, v in CLI_PRE_TOOL.items() if k != "toolArgs"}
    assert A.adapters.detect(bare) == "vscode_copilot"
    assert json.loads(A.handle(bare, deny_all)[0])["permissionDecision"] == "deny"


def test_copilot_cli_deny_is_the_documented_top_level_permission_decision():
    """camelCase hooks read {permissionDecision, permissionDecisionReason} at the top level."""
    text, code, _event, _decision = A.handle(CLI_PRE_TOOL_STR, deny_all)
    assert code == 0
    assert json.loads(text) == {"permissionDecision": "deny", "permissionDecisionReason": "test-deny"}
    named = dict(CLI_PRE_TOOL, hookEventName="preToolUse")
    assert json.loads(A.handle(named, deny_all)[0])["permissionDecision"] == "deny"
    assert A.handle(CLI_PRE_TOOL, allow_all)[0] == ""


def test_copilot_cli_cannot_rewrite_input_so_a_transform_blocks():
    text, _code, _event, _decision = A.handle(CLI_PRE_TOOL, lambda _e: Decision.transform({"command": "ls"}, "safer"))
    out = json.loads(text)
    assert out["permissionDecision"] == "deny" and "cannot modify input" in out["permissionDecisionReason"]


def test_copilot_cli_post_tool_is_told_apart_by_its_tool_result():
    raw = dict(CLI_PRE_TOOL, toolResult={"resultType": "success", "textResultForLlm": "done"})
    ev = A.adapters.get("vscode_copilot").parse(raw)
    assert (ev.event, ev.output) == (A.POST_TOOL, "done")


def test_a_live_write_carries_its_path_and_file_text_to_the_policy():
    """Write (file creation) sends `file_text`; only the memory tool's file_text was read, so a
    content guard saw None and allowed the call (Windows capture, 2026-09-28)."""
    ev = A.adapters.get("vscode_copilot").parse(VS_LIVE_WRITE)
    assert (ev.event, ev.tool) == (A.PRE_TOOL, "Write")
    assert ev.path == VS_LIVE_WRITE["tool_input"]["path"]
    assert ev.content == "example file text"


def test_both_stop_spellings_parse_to_stop_and_are_claimed():
    """With one command under agentStop and Stop, both fire on every turn end (2026-09-28); the
    camelCase one names no event at all, and was read as a preToolUse."""
    mod = A.adapters.get("vscode_copilot")
    for raw in (VS_LIVE_STOP, CLI_LIVE_AGENT_STOP):
        assert A.adapters.detect(raw) == "vscode_copilot"
        ev = mod.parse(raw)
        assert ev.event == A.STOP
        assert ev.session_id == "00000000-0000-0000-0000-000000000000"
        assert ev.cwd == "C:\\example\\repo"


def test_a_stop_block_answers_both_spellings_at_the_top_level_and_nested():
    """Live on VS Code 1.151.1, a Copilot session ignored the nested answer alone (2026-12-23)."""
    for raw in (VS_LIVE_STOP, CLI_LIVE_AGENT_STOP):
        out = json.loads(A.handle(raw, deny_all)[0])
        assert (out["decision"], out["reason"]) == ("block", "test-deny")
        assert out["hookSpecificOutput"] == {
            "hookEventName": "Stop",
            "decision": "block",
            "reason": "test-deny",
        }
        assert A.handle(raw, allow_all)[0] == ""


def test_a_subagent_stop_block_answers_the_same_way():
    """By analogy with Stop and GitHub's reference; not yet witnessed live."""
    raw = {"timestamp": "t", "hook_event_name": "SubagentStop", "stop_hook_active": False}
    out = json.loads(A.handle(raw, deny_all)[0])
    assert out["decision"] == out["hookSpecificOutput"]["decision"] == "block"


def test_the_nameless_camel_case_subagent_start_is_claimed_here_only():
    assert A.adapters.claimants(CLI_LIVE_SUBAGENT_START) == ["vscode_copilot"]
    text, code, event, _ = A.handle(CLI_LIVE_SUBAGENT_START, deny_all)
    assert (event.event, event.session_id, event.cwd) == (
        A.SUBAGENT_START,
        CLI_LIVE_SUBAGENT_START["sessionId"],
        CLI_LIVE_SUBAGENT_START["cwd"],
    )
    assert (text, code) == ("", 0)


@pytest.mark.parametrize("extra", ({"stopReason": "end_turn"}, {"toolName": "bash"}, {"toolArgs": {}}))
def test_a_subagents_stop_or_tool_call_is_not_read_as_its_start(extra):
    raw = dict(CLI_LIVE_SUBAGENT_START, **extra)
    assert A.adapters.get("vscode_copilot").parse(raw).event != A.SUBAGENT_START
