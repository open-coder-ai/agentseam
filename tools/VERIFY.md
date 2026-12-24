# Verifying an adapter against a real agent

Thirteen of the seventeen adapters here rest on documentation, source or a third-party install and
have never had a real payload put through them; Claude Code, Codex CLI, Cursor and VS Code Copilot
have. The matrix says so — `agentseam matrix --json` reports a `basis` per agent, and only Claude
Code's, Codex CLI's and VS Code Copilot's are `live-run`. Docs go stale and field names get misread,
and nothing in this repository would notice.

This turns an hour at a real machine into evidence.

## What you run

```bash
python3 tools/capture.py detect                    # which agents look installed here
python3 tools/capture.py install --agent cursor    # wire a recording probe
```

Then **use that agent normally for a minute.** Anything is useful; the more of its lifecycle
you touch, the more we learn:

- start a session, ask it something
- have it read a file
- have it run a shell command
- have it write or edit a file
- let it finish, then end the session

```bash
python3 tools/capture.py report                    # the findings
python3 tools/capture.py uninstall --agent cursor  # remove the probe
```

Paste the report back. Repeat for whichever other agents you have.

### Codex

Start it with `codex --no-daemon`: without that flag `/quit` only disconnects from a background
server, and `SessionEnd` is not captured. Trust the folder, then trust the new hooks ("Trust all
and continue", or `/hooks`). Ask it to run a command, type `/compact`, then `/quit`.
On Windows the non-admin sandbox is enough.

## Gate trials in a desktop app (Cursor)

The desktop app has no command line, so `--driver manual` prepares each trial and you work the app.
In PowerShell, from the clone, with the version from Cursor's Help > About:

```powershell
python tools/experiment.py run --agent cursor --driver manual --event all --agent-version <version> --record --reporter @yourhandle
```

It prints one folder to open in Cursor, once. Turn off your own Cursor hooks and third-party plugins
first. Then, nine times: start a new chat, paste the prompt it shows (also put on the clipboard),
wait for Cursor to stop, press Enter. Where nothing ran, and at `stop`, it also asks you to confirm
that Cursor had finished; `y` records, `r` redoes, `s` skips. A trial whose hook never ran is never
recorded.

The two `crash-failclosed` runs do not go into the recording, which has no field for a hook setting.
The kit prints them as a `method` line for the `fail_mode` evidence in `matrix.json`. `--record`
replaces a gate's earlier trials, so record a gate in one run, without `--trial`.

### VS Code Copilot

Turn on, or check, before you start: the folder is trusted when VS Code asks; the `chat.useHooks` user setting is not
`false`; use the Chat view, not the Agents window, with **Session Target** set to **Copilot**. Turn
`chat.hooks.showWarnings` on so hook errors show.

```powershell
python tools/experiment.py run --agent vscode_copilot --driver manual --event all --agent-version <version> --record --reporter @yourhandle
```

Open the folder it prints and type `/hooks` in the chat: `agentseam.json` must be listed with no "Won't run" badge.
There are seven runs. The `stop` deny run makes the agent continue about ten times, and each turn is a model request.

VS Code's Hooks page may mark the file as "the deprecated Local hook format": it ran in a Copilot session on 1.151.1.
The mark follows from the PascalCase event names, which GitHub's hooks reference documents as its VS Code compatible
format; what VS Code removes in February 2027 is the Local harness, and its migration guide calls the mark a
compatibility risk, not proof that a hook is broken.

Press Enter only after the final reply. A result that disagrees with `matrix.json` is a finding, not a mistake to
redo. On 1.151.1 a failing `preToolUse` hook denied the call where the row says it fails open. The row keeps `open` on
purpose, because it also covers setups that let a failing hook through; its notes say which. That result reads
`stricter-than-claimed`, which is shown and does not fail. Any other mismatch fails `tools/probe_ci.py`, so such a
recording lands together with whatever settles the row.

## Why it is safe to run

- **The probe always allows.** It records, answers "allow" in the agent's own dialect,
  and exits 0. It cannot block a tool call, so it cannot interfere with real work.
  Verification that costs you a broken session is not worth running, and would not get run
  twice. (The in-dialect answer is not optional: Cursor's permission gates treat a silent
  hook as a refusal and reject the command -- witnessed live before this was fixed.)
- **Nothing sensitive is written down.** Payloads are reduced to shape *before* anything
  touches disk: keys and types are kept, values are replaced with markers like `<str:41>`.
  A short allowlist of protocol enums survives (`hook_event_name`, `tool_name`) because
  those are the whole point. Prompts, file contents, paths, session ids and emails do not.
  `tests/test_capture_kit.py` asserts the strong version of this — no input string may
  appear in the output — and runs the real probe to prove it rather than reading its source.
- **Uninstall is surgical.** The probe is installed under its own ownership marker, so
  removing it leaves any hooks you already had untouched.
- Captures land in `.capture/captured.<pid>.jsonl` -- one file per probe process, gitignored, already safe to share. One file per process rather than one shared file because agents run hooks concurrently (Cursor spawns parallel subagents), and interleaved appends to a shared file tear records in half.

## What the report tells us

- **events we do not know about** — a vendor event with no mapping here. The most valuable
  line in the report: it is a capability we are not offering because we did not know it
  existed.
- **claimed by our adapter: n/m** — payloads our detection failed to recognise. Anything
  below 100% is a live bug: an unidentified payload is allowed through.
- **parse failures** — the adapter crashed on a real payload.
- **key paths observed** — the true shape, to diff against what the adapter reads. A field
  we read that is not in this list is a field we are getting as `None` in production.
- **mapped but not observed** — usually just a hook that did not fire in your session.
  Only interesting if you know you triggered it.

## If nothing is captured

That is a finding, not a failure. It means the hook never fired, which points at the config
path or format being wrong for your version — exactly the kind of thing documentation does
not tell you. Report it with the agent's version.
