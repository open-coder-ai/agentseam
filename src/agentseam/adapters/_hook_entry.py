"""Hook-config renderers for config-driven adapters, selected by the entry's `hook_entry`."""

from __future__ import annotations

import zlib as _zlib

from ..contract import POST_TOOL, PRE_TOOL, SKILL_SHELL, TOOL_FAILURE
from ._hook_json import hj_reverse
from ._windows import powershell_command

#: entry_extra keys that carry a PowerShell-callable copy of the command. In a bundle,
#: `powershell_command` is inlined only for vendors whose entry_extra names one of these;
#: elsewhere the branch below is unreachable because entry_extra is empty.
_WINDOWS_KEYS = ("commandWindows", "windows")

#: The events a tool-name matcher means anything at. Elsewhere a vendor ignores it or reads it
#: as something else (Claude Code's SessionStart matcher is the session source), so a `Bash`
#: meant for pre_tool would silently stop a stop or session hook from ever firing.
_MATCHER_EVENTS = (PRE_TOOL, POST_TOOL, TOOL_FAILURE, SKILL_SHELL)


def _hook_dict(cfg, command):
    entry = {"type": "command", "command": command}
    for key, value in cfg["hook_entry"].get("entry_extra", {}).items():
        if key in _WINDOWS_KEYS:
            entry[key] = powershell_command(command)
        else:
            entry[key] = value
    return entry


def _flat_list_rule(hook_entry, ev, name, command, matcher):
    """One `[[hooks]]` rule, under the vendor's own key names where `rule_keys` renames them."""
    rule = {"event": name, "command": command}
    if hook_entry["matcher"] and ev in _MATCHER_EVENTS:
        matcher = matcher or hook_entry.get("default_match")
        if matcher:
            rule["matcher"] = matcher
    if "rule_name_prefix" in hook_entry:
        # Vibe dedupes [[hooks]] by name across files; the command's checksum keeps two owners' rules apart.
        rule["name"] = "%s%s-%08x" % (hook_entry["rule_name_prefix"], name, _zlib.crc32(command.encode("utf-8")))
    keys = hook_entry.get("rule_keys", {})
    return {keys.get(key, key): value for key, value in rule.items()}


def _flat_list_wrapper(hook_entry, reverse, canonical_events, command, matcher):
    rules = []
    for ev in canonical_events:
        name = reverse.get(ev)
        if name:
            rules.append(_flat_list_rule(hook_entry, ev, name, command, matcher))
    return rules


def _flag_fail_closed(hook_entry, reverse, rules):
    """Set the entry's opt-in fail-closed flag on the rules at its `fail_closed_rule` events."""
    opt_in = hook_entry.get("fail_closed_rule")
    if not opt_in:
        return rules
    event_key = hook_entry.get("rule_keys", {}).get("event", "event")
    wires = {reverse[ev] for ev in opt_in["events"] if ev in reverse}
    for rule in rules:
        if rule[event_key] in wires:
            rule[opt_in["key"]] = True
    return rules


def _cursor_wrapper(cfg, reverse, canonical_events, command, *, fail_closed):
    gates = cfg["verdicts"]["answer_events"]
    allow_silent = cfg["verdicts"].get("allow_silent_events", ())
    hooks = {}
    for ev in canonical_events:
        name = reverse.get(ev)
        if not name:
            continue
        entry = {"command": command}
        if fail_closed and name in gates and name not in allow_silent:
            entry["failClosed"] = True
        hooks.setdefault(name, []).append(entry)
    return {"version": 1, "hooks": hooks}


def _flat_entries_wrapper(hook_entry, reverse, canonical_events, command):
    hooks = {}
    for ev in canonical_events:
        name = reverse.get(ev)
        if not name:
            continue
        hooks.setdefault(name, []).append({"command": command})
        extra = hook_entry.get("also_wires", {}).get(ev)
        if extra:
            hooks.setdefault(extra, []).append({"command": command})
    return {"hooks": hooks}


def _hook_dir_wrapper(reverse, canonical_events, command):
    """File name -> command: one executable per event, named exactly as the wire event (cline)."""
    return {reverse[ev]: command for ev in canonical_events if reverse.get(ev)}


def _default_wrapper(cfg, reverse, canonical_events, command, matcher):
    hook_entry = cfg["hook_entry"]
    hooks = {}
    for ev in canonical_events:
        name = reverse.get(ev)
        if not name:
            continue
        for wire in (name, hook_entry.get("also_wires", {}).get(ev)):
            if not wire:
                continue
            if wire in hook_entry.get("flat_events", ()):
                hooks.setdefault(wire, []).append(_hook_dict(cfg, command))
                continue
            entry = {"hooks": [_hook_dict(cfg, command)]}
            wire_matcher = matcher or hook_entry.get("default_match_at", {}).get(ev) or hook_entry.get("default_match")
            if wire_matcher and hook_entry["matcher"] and ev in _MATCHER_EVENTS:
                entry["matcher"] = wire_matcher
            hooks.setdefault(wire, []).append(entry)
    if hook_entry.get("group"):
        return {hook_entry["group"]: hooks}
    return hooks if hook_entry.get("bare") else {"hooks": hooks}


def hook_entry_config(cfg, canonical_events, command, matcher=None, *, fail_closed=None):
    """The vendor's hooks-config fragment wiring `command` for these canonical events.

    `fail_closed` is read by the `cursor` wrapper, whose gates fail open unless the entry
    says otherwise (None means True there; a False installs an observer, not a gate), and
    by a `flat_list` entry's `fail_closed_rule`, which None leaves off: an opt-in.
    """
    hook_entry = cfg["hook_entry"]
    reverse = hj_reverse(cfg)
    wrapper = hook_entry["wrapper"]
    if wrapper == "flat_list":
        rules = _flat_list_wrapper(hook_entry, reverse, canonical_events, command, matcher)
        return _flag_fail_closed(hook_entry, reverse, rules) if fail_closed else rules
    if wrapper == "cursor":
        return _cursor_wrapper(
            cfg, reverse, canonical_events, command, fail_closed=True if fail_closed is None else fail_closed
        )
    if wrapper == "flat_entries":
        return _flat_entries_wrapper(hook_entry, reverse, canonical_events, command)
    if wrapper == "hook_dir":
        return _hook_dir_wrapper(reverse, canonical_events, command)
    return _default_wrapper(cfg, reverse, canonical_events, command, matcher)


#: TOML basic-string escapes. Every other C0 control (and U+007F) takes the \\uXXXX form;
#: a raw one is a parse error, and Kimi rejects the WHOLE config.toml over a bad entry.
_TOML_ESCAPES = {"\\": "\\\\", '"': '\\"', "\b": "\\b", "\t": "\\t", "\n": "\\n", "\f": "\\f", "\r": "\\r"}


def _toml_char(ch):
    if ch in _TOML_ESCAPES:
        return _TOML_ESCAPES[ch]
    return "\\u%04X" % ord(ch) if ch < " " or ch == "\x7f" else ch


def _toml_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return '"%s"' % "".join(_toml_char(ch) for ch in str(value))


#: Kimi Code's four fields, and Mistral Vibe's name/type/match spelling of the same rule plus its strict flag.
_TOML_RULE_KEYS = ("name", "event", "type", "matcher", "match", "command", "timeout", "strict")


def render_config(rules):
    """Emit `[[hooks]]` tables. Only the documented fields, in a documented order."""
    blocks = []
    for rule in rules:
        lines = ["[[hooks]]"]
        for key in _TOML_RULE_KEYS:
            if rule.get(key) is not None:
                lines.append("%s = %s" % (key, _toml_value(rule[key])))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"
