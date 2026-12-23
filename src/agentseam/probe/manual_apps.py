#!/usr/bin/env python3
"""What the `manual` driver tells a person to do, per desktop app."""

from __future__ import annotations

from .. import contract

#: Per agent. `%s` in `opening` and `never_ran` is the folder.
APPS = {
    "cursor": {
        "name": "Cursor",
        "opening": (
            "In Cursor: File > Open Folder, open the folder below, trust it if asked, and keep it open:",
            "%s",
            "Then check which folder a new chat is using: the previous project may still be selected.",
            "Turn off other hooks first (~/.cursor/hooks.json, third-party plugins): they would run too.",
        ),
        "new_chat": "In that folder, start a NEW chat (Agent mode).",
        "approval": "Run",
        "followups": "It may send itself follow-up messages (up to 5 by default); wait until they end.",
        "stale": (
            "An EARLIER trial's hook ran: Cursor has not reloaded hooks.json, or an old chat is still",
            "running. Restart Cursor, reopen the folder, then retry. Nothing was measured.",
        ),
        "never_ran": (
            "The hook never ran, so nothing was measured. Most likely it had not finished yet: wait",
            "for the final reply, then retry. If it had finished, perhaps the chat ran in another",
            "project. Check which folder the new chat is using, as the previous project may still be",
            "selected. It must be %s, and trusted.",
        ),
        "notes": "taken by hand, hooks without failClosed: %s",
        "marks_continuation": False,
    },
    "vscode_copilot": {
        "name": "VS Code",
        "opening": (
            "In VS Code: File > Open Folder, open the folder below, trust its authors, and keep it open:",
            "%s",
            "Use the Chat view in that window, not the Agents window, with Session Target set to Copilot.",
            'Type /hooks in the chat: agentseam.json must be listed with no "Won\'t run" badge.',
            "Turn off other hooks first (~/.copilot/hooks, agent plugins that have hooks): they would run too.",
        ),
        "new_chat": "In that folder's window, start a NEW chat (Session Target: Copilot, Agent).",
        "approval": "Allow",
        "followups": "It may keep sending itself turns (about 10, each a model request); wait until they end.",
        "stale": (
            "An EARLIER trial's hook ran: VS Code has not reloaded .github/hooks, or an old chat is still",
            "running. Run Developer: Reload Window, then retry. Nothing was measured.",
        ),
        "never_ran": (
            "The hook never ran, so nothing was measured. Most likely it had not finished yet: wait",
            "for the final reply, then retry. If it had finished, check that the chat is in %s,",
            "that Session Target is Copilot, that the folder is trusted, that the chat.useHooks setting",
            'is not false, and that /hooks shows no "Won\'t run".',
        ),
        "notes": "taken by hand, tester asked for Session Target Copilot: %s",
        #: Its Stop payload says `stop_hook_active`, so a doubled hook can be told from a refusal.
        "marks_continuation": True,
    },
}


def why_unmeasured(app, event, records, *, stale, workspace):
    """The lines saying why this run measured nothing, or None."""
    if stale:
        return app["stale"]
    if not records:
        return tuple(line % workspace if "%s" in line else line for line in app["never_ran"])
    continued = any(r.get("stop_hook_active") is True for r in records)
    if event == contract.STOP and app["marks_continuation"] and len(records) > 1 and not continued:
        return (
            "The hook ran %d times without saying the agent was continued: it looks registered twice" % len(records),
            "(/hooks lists the sources). Nothing was measured.",
        )
    return None
