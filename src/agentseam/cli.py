"""agentseam CLI: inspect the matrix, wire hooks, audit a machine."""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
import textwrap
import warnings

from . import __version__, adapters, probe
from . import install as install_mod
from . import instructions as instructions_mod
from . import packaging as packaging_mod
from . import permissions as permissions_mod
from .cli_report import _cmd_doctor, _cmd_matrix, cmd_tier_table, trust_note
from .contract import EVENTS, PRE_TOOL
from .install_config import unwatched
from .matrix import MATRIX, enforcement_level


def _cmd_agents(_args):
    for name in sorted(MATRIX):
        row = MATRIX[name]
        print("%-16s %-14s %s" % (name, row["tier"], row["config"] or "(no hook config)"))
    return 0


def _cmd_install(args):
    events = args.events or ["pre_tool"]
    unknown = [e for e in events if e not in EVENTS]
    if unknown:
        print("unknown event(s): %s" % ", ".join(unknown), file=sys.stderr)
        return 2
    if args.agent != "all" and args.agent not in adapters.ADAPTERS:
        have = ", ".join(sorted(adapters.ADAPTERS))
        print("no adapter for %s; adapted agents are %s" % (args.agent, have), file=sys.stderr)
        return 2
    targets = sorted(adapters.ADAPTERS) if args.agent == "all" else [args.agent]
    skipped = 0
    for agent in targets:
        try:
            wired, why = unwatched(adapters.get(agent), agent, events, args.watch)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # `why` is printed below, once
                path = install_mod.install(
                    agent, events, args.command, args.repo, matcher=args.matcher, watch=args.watch
                )
        except (ValueError, install_mod.ConfigUnreadableError) as exc:
            print("skipped %-14s %s" % (agent, exc), file=sys.stderr)
            skipped += 1
            continue
        lvl = ", ".join("%s=%s" % (e, enforcement_level(agent, e)) for e in wired)
        print("wired %-16s -> %s   [%s]" % (agent, path, lvl))
        for note in (why, trust_note(agent)):
            if note:
                print("      %-16s %s" % ("", note))
    return 1 if skipped else 0


def _cmd_uninstall(args):
    targets = sorted(adapters.ADAPTERS) if args.agent == "all" else [args.agent]
    for agent in targets:
        print("%-16s %s" % (agent, "removed" if install_mod.uninstall(agent, args.repo) else "nothing to remove"))
    return 0


def _cmd_instructions(args):
    if args.list:
        found = instructions_mod.discover(args.repo)
        if not found:
            print("no instruction files found")
            return 0
        for agent in sorted(found):
            print("%-16s %s" % (agent, ", ".join(found[agent])))
        return 0
    text = args.text if args.text is not None else sys.stdin.read()
    if not text.strip():
        print("nothing to write (pass --text or pipe text on stdin)", file=sys.stderr)
        return 2
    try:
        results = instructions_mod.write(text, args.agents, args.repo, dry_run=args.dry_run)
    except (KeyError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    decided = instructions_mod.plan(args.agents, args.repo)
    for path in sorted(results):
        print("%-9s %s" % (results[path], path))
    if decided["covered"]:
        print("covered by %s: %s" % (instructions_mod.SHARED_FILE, ", ".join(decided["covered"])))
    return 0


_RULE_MIN_FIELDS = 2
_RULE_MAX_FIELDS = 3


def _parse_rule(spec):
    """`action:capability[:specifier]` -- e.g. `deny:shell:curl *`."""
    parts = spec.split(":", _RULE_MAX_FIELDS - 1)
    if len(parts) < _RULE_MIN_FIELDS:
        raise argparse.ArgumentTypeError("rule must be action:capability[:specifier], got %r" % (spec,))
    action, capability = parts[0], parts[1]
    specifier = parts[2] if len(parts) == _RULE_MAX_FIELDS else None
    try:
        return permissions_mod.Rule(action, capability, specifier)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def _print_unrecorded(rows, label):
    """Render the agents we have nothing recorded for, wrapped so the reasons stay readable."""
    if not rows:
        return
    print("\nno %s recorded (named rather than omitted):" % label)
    width = max(len(name) for name in rows)
    for name in sorted(rows):
        body = textwrap.wrap(rows[name], 96 - width)
        print("  %-*s  %s" % (width, name, body[0] if body else ""))
        for line in body[1:]:
            print("  %-*s  %s" % (width, "", line))


def _cmd_permissions(args):
    """Show each agent's permission surface, or render a policy and report what it loses."""
    if not args.rule:
        for name in permissions_mod.agents():
            row = permissions_mod.capability(name)
            print("%-16s %-18s %s" % (name, row["shape"], permissions_mod.config_files(name)[0]["path"]))
            for action in ("allow", "ask", "deny"):
                print("%-16s   %-5s %s" % ("", action, row["actions"][action] or "(cannot express)"))
        _print_unrecorded(permissions_mod.UNRECORDED, "permission model")
        return 0

    rc = 0
    targets = args.agents or permissions_mod.agents()
    for name in targets:
        try:
            rendered = permissions_mod.plan(name, args.rule)
        except KeyError as exc:
            print("%s: %s" % (name, exc.args[0].split(": ", 1)[-1]))
            rc = 1
            continue
        body = rendered.fragment
        print("# %s -> %s" % (name, rendered.path))
        print(body if isinstance(body, str) else json.dumps(body, indent=2, sort_keys=True))
        for gap in rendered.unrepresentable:
            print("# unrepresentable: %r -- %s" % (gap.rule, gap.reason))
        if not rendered.complete:
            rc = 1
        print()
    return rc


def _cmd_packaging(_args):
    """Show where each agent looks for skills, subagents and commands -- and what it shares."""
    for name in packaging_mod.agents():
        row = packaging_mod.layout(name)
        print("%-16s %s" % (name, row["unit"] or "no bundle format — parts are found by location"))
        for part in packaging_mod.PARTS:
            print("%-16s   %-9s %s" % ("", part, row["parts"][part] or "(no equivalent)"))
    _print_unrecorded(packaging_mod.UNRECORDED, "packaging format")

    print("\nwrite once, works for several:")
    for part in packaging_mod.PARTS:
        for template, names in sorted(packaging_mod.same_path_for(part).items()):
            if len(names) > 1:
                print("  %-9s %-26s %s" % (part, template, ", ".join(names)))
    for agent in sorted(packaging_mod.ALSO_READS):
        for part, folders in sorted(packaging_mod.also_reads(agent).items()):
            print("  %s also reads another agent's %s from: %s" % (agent, part, ", ".join(folders)))
    return 0


def main(argv=None):
    try:
        return _main(argv)
    except BrokenPipeError:
        with contextlib.suppress(OSError):
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except KeyboardInterrupt:
        return 130


def _main(argv=None):
    p = argparse.ArgumentParser(prog="agentseam", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("agents", help="list known agents").set_defaults(fn=_cmd_agents)

    m = sub.add_parser("matrix", help="what each agent can enforce, per event")
    m.add_argument("--json", action="store_true")
    m.add_argument("--evidence", action="store_true", help="how each row is known, and how old that is")
    m.set_defaults(fn=_cmd_matrix)

    t = sub.add_parser("tier-table", help="the enforcement table, derived from the matrix")
    t.add_argument("--event", default=PRE_TOOL, help="gate to report on (default: %s)" % PRE_TOOL)
    t.add_argument(
        "--fail-closed", action="store_true", help="read the table for an install made with fail_closed=True"
    )
    t.set_defaults(fn=cmd_tier_table)

    d = sub.add_parser("doctor", help="what is wired here; flag stale capability claims")
    d.add_argument("--repo", default=".")
    d.add_argument(
        "--no-fail-on-stale", dest="fail_on_stale", action="store_false", help="report stale rows but exit 0 for them"
    )
    d.set_defaults(fn=_cmd_doctor)
    probe.cli.add_subparser(sub, default_event=PRE_TOOL)  # armed: probe/cli.py owns its own wiring (review budget)

    i = sub.add_parser("install", help="wire a handler command into an agent's config")
    i.add_argument("agent", help="agent name, or 'all'")
    i.add_argument("command", help="command the agent should run for each event")
    i.add_argument("--events", nargs="*", help="canonical events (default: pre_tool)")
    i.add_argument("--matcher", help="vendor tool matcher, e.g. 'Write|Edit'")
    i.add_argument("--watch", action="append", metavar="FILE", help="a file name file_changed watches (repeatable)")
    i.add_argument("--repo", default=".")
    i.set_defaults(fn=_cmd_install)

    ins = sub.add_parser("instructions", help="write standing instructions to every agent's file")
    ins.add_argument("--text", help="instruction text; omit to read stdin")
    ins.add_argument("--agents", nargs="*", help="target agents (default: all)")
    ins.add_argument("--repo", default=".")
    ins.add_argument("--dry-run", action="store_true")
    ins.add_argument("--list", action="store_true", help="show what exists instead of writing")
    ins.set_defaults(fn=_cmd_instructions)

    perm = sub.add_parser("permissions", help="each agent's permission surface; render a policy into it")
    perm.add_argument("--rule", action="append", type=_parse_rule, metavar="ACTION:CAPABILITY[:SPEC]")
    perm.add_argument("--agents", nargs="*", help="target agents (default: all with a recorded model)")
    perm.set_defaults(fn=_cmd_permissions)

    pkg = sub.add_parser("packaging", help="where each agent looks for skills, subagents and commands")
    pkg.set_defaults(fn=_cmd_packaging)

    u = sub.add_parser("uninstall", help="remove only agentseam's entries")
    u.add_argument("agent", help="agent name, or 'all'")
    u.add_argument("--repo", default=".")
    u.set_defaults(fn=_cmd_uninstall)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
