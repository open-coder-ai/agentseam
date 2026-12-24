# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.6.0] - 2026-12-24

**Upgrading:** every `bundler.bundle()` output changes at least in its version line, so regenerate and re-pin any you
pin by hash. Only VS Code Copilot's runtime and installed config behave differently; for Claude Code, Codex CLI and
Cursor the rest of the difference is evidence dates. Python 3.10 is now the minimum.

### Added
- **`agentseam probe run --driver manual` (Cursor desktop).** The kit prepares each gate trial in one folder, you send
  the prompt in the app and press Enter, and the usual classifier reads the result. `--event all` covers the three
  gates in nine runs. A hook that never ran is retried or skipped, never recorded.
- **`--driver manual` covers `vscode_copilot`** (VS Code's Chat view, Copilot session target) in seven runs. A run is
  not read when the agent worked in another folder, the probe died before answering, or `Stop` fired twice without
  saying it was continued. On Windows its probe command is written for PowerShell, and the `transform` trial keeps the
  tool's other input fields.
- **`agentseam doctor --no-fail-on-stale`.** Stale rows are still printed but no longer set the exit code. The default
  is unchanged: `doctor` exits 1 for a row older than 90 days.

### Changed
- **VS Code Copilot: a `PreToolUse` verdict is also sent at the top level** (`permissionDecision`,
  `permissionDecisionReason`, `modifiedArgs` for a rewrite), where GitHub's hooks reference documents it. The nested
  `hookSpecificOutput` stays for the Local harness. With both sent, a deny blocked and a rewrite ran in a Copilot
  session at 1.151.1 (Windows, 2026-12-24).
- **VS Code Copilot: the installed file says `"version": 1`.** Files written before keep working and gain it on the
  next install. An uninstall that empties the file now leaves `{"version": 1}`.
- **VS Code Copilot: more nameless camelCase payloads are read by their fields**: `userPromptSubmitted`, `sessionStart`,
  `sessionEnd`, and `subagentStop` (read as `stop` before). Shapes are from GitHub's reference, not captures. A shape
  that fits two events or none is not claimed.
- **VS Code Copilot is re-witnessed at 1.151.1** (Copilot session, Windows, 2026-12-23). The gate trials were driven by
  hand and all seven mapped events were seen to fire, so the row is now `live-run`. A `preToolUse` hook that ran and
  exited 1 denied the call; `pre_tool` still claims fail open, for the setups that let it through. Refusals at
  `PostToolUse` and `SubagentStop` were not tried and now rest on `vendor-source`. No block, rewrite or fail-mode claim
  changed.
- **A vendor stricter than its row no longer fails the probe gates.** `fail_mode` or `timeout_fail_mode` claimed `open`
  and measured `closed` reads `stricter-than-claimed` in `probe run`, `probe conformance` and `tools/probe_ci.py`: shown
  and counted, not failed. The reverse, and every other mismatch, still fails.
- **The probe's Cursor hook command is written for PowerShell on Windows**, where the earlier quoted interpreter path
  is not a command, so the hook would not have run. The `timeout` trial now sets a 5 s hook timeout for Cursor too.
- **`agentseam probe run --driver harness` uses its own Codex command line** (`probe_argv` in `harness.json`), adding
  `--skip-git-repo-check`, `--trust` and `--dangerously-bypass-hook-trust`. The last runs every enabled hook without
  review and `--trust` writes a project entry per trial, so use a throwaway `CODEX_HOME`. The shared `argv` is unchanged.
- **The staleness watcher keeps one tracking issue per agent**, titled `evidence: <agent> — re-witness wanted`, and
  updates it in place (older versioned titles are adopted). It reports evidence older than 90 days as well as drift. It
  closes the issue once every measured row is current or, for an agent with no release feed, within 90 days; an
  unreachable feed closes nothing. The instructions work from a clone: `agentseam probe run` for the gate events, the
  capture kit for the rest.
- **The staleness watcher gives a new release a 30-day grace.** A drifted row asks for new evidence only when its
  evidence is more than 30 days old or the major version changed, and a tracking issue closes once every measured row
  is current or within the grace. The table still says `drifted` and shows the days left, `--json` adds
  `grace_days_left`, and exit codes, `doctor`, `matrix` and the published levels are unchanged.
- **Claude Code is re-witnessed at 2.1.354** (Linux, 2026-12-21). All 24 gate trials match 2.1.275, and twelve events
  were seen to fire. The nine outside the gates are now `live-run-partial`, because only payload recognition was
  checked there. No block, rewrite or fail-mode claim changed.
- **Codex CLI is re-witnessed at 0.179.0** (Windows, non-admin sandbox, 2026-12-21). All nine asserted gate claims
  agree, and all nine mapped events were seen to fire, so the row is now `live-run`. The six outside the gates are
  `live-run-partial`: only recognition was checked, and the adapter did not claim the `SessionEnd` payload, which reads
  as Claude Code's (installed hooks name their agent). No block, rewrite or fail-mode claim changed. With a second
  recording, `agentseam probe conformance` now compares the two agents, and they agree on every trial at all three gates.
- **Cursor is re-witnessed at 3.35.11** (desktop app, Agents Window, Windows, 2026-12-21). The gate trials were driven
  by hand and all seven asserted claims agree; eight events were seen to fire. `sessionEnd`, `subagentStart` and
  `subagentStop` did not fire there (see the next entry). No block, rewrite or fail-mode claim changed.
- **Cursor's `sessionEnd`, `subagentStart` and `subagentStop` are re-witnessed at 3.36.4** (editor side-panel chat,
  Windows, 2026-12-24), so every claimed event has been seen to fire and the row is now `live-run`. They did not fire
  in the Agents Window at 3.35.11, and `sessionStart` did not fire in this run. No claim changed.
- **The manual probe names the usual reason a hook never runs:** Cursor may still have the previous project selected.
  Its retry-or-skip question now asks again on any answer other than `r` or `s`.

### Fixed

- **VS Code Copilot: a `Stop` refusal is honoured in a Copilot session.** The adapter now answers `decision` and `reason`
  at the top level as well as inside `hookSpecificOutput`; VS Code 1.151.1 ignored the nested answer alone (live,
  2026-12-23). `SubagentStop` answers the same way, by analogy and GitHub's reference; that one is untested.
- **VS Code Copilot: the camelCase, nameless `SubagentStart` payload is claimed and parsed** as `subagent_start`.
- **`--driver manual` wording and stop checks.** A missing hook is first put down to pressing Enter too early, the
  `git init` hint is gone, and an uncontinued `Stop` asks that the agent has been quiet; a hook that runs while you
  answer voids the run.
- **A retried `--driver manual` trial gets its own probe**, so a call from the abandoned chat is reported as an earlier
  trial's instead of being counted into the new attempt.
- **A replayed `probe run` without `--trial` takes only the trials the recording holds**; a partial recording used to
  end in `NoRecording`.
- **The probe can measure Codex CLI 0.179.0.** `--driver harness` never reached the hook. The `timeout` trial now caps
  the hook at 5 s (Codex's default is 600 s). At `stop` the probe stops refusing after 10 calls, because Codex never ends
  a refused Stop itself, and `escalate` there no longer reads `prompted` when the driver finished.
- **Probe runs on Windows and killed runs.** The scratch workspace inherits the TEMP directory's ACL, so Codex's
  sandbox can write in it (CPython 3.12.4+ makes `mkdtemp` owner-only there); a blocked `allow` no longer blames only
  the dialect. A sentinel written as UTF-16 by Windows PowerShell 5.1 is counted, driver
  output is decoded as UTF-8, the driver gets no stdin, and a timed-out run no longer breaks `--json`. When the hook
  never fired and the driver failed, the reading gives its exit code and stderr.
- **The staleness watcher follows VS Code releases for `vscode_copilot` and `copilot`** (`microsoft/vscode`). Both
  rows pin VS Code builds, and the former feed, `microsoft/vscode-copilot-release`, returned an HTTP error in CI on
  2026-12-22.
- **The probe's `timeout` trial now reaches a timeout on Claude Code.** It sets a 5 s timeout on the hook entry. The
  default at `PreToolUse` and `Stop` is 600 s, longer than the trial's 90 s sleep, so earlier readings there repeated
  `silence`. The reference agent now uses the documented 600 s and 30 s defaults and honours a per-hook `timeout`.
- **Evidence age no longer fails CI on unrelated pull requests.** The CI smoke step runs
  `doctor --no-fail-on-stale`.
- **The stale-issue workflow can reset its saved state** (`actions: write`), and it now exempts issues labelled
  `evidence`, `evidence wanted` or `help wanted`.
- **The staleness watcher no longer understates a gap when a row's events share one version.** It read the row's
  `verified` record instead, so `codex_cli` showed 0.169.0 while its per-event evidence was 0.150.1.

### Removed
- **Python 3.9 support.** The floor is now 3.10 (`requires-python = ">=3.10"`). CI could no longer install 3.9 (the
  runner image has none), so the claimed floor was untested.

## [0.5.0] - 2026-11-28

### Added
- **A canonical `skill_shell` event, mapped to Claude Code's `PreSkillShellCommand`.** Claude Code 2.1.332 runs the
  shell command a skill injects (`` !`cmd` `` or a ```` ```! ```` block) when the skill loads, and `PreToolUse` does
  not fire for it; an owner witness on 2.1.332 saw `git commit --no-verify` run that way past a `PreToolUse` guard.
  `skill_shell` is its own event because a canonical event maps to one wire event, so `install(agent, ["pre_tool"])`
  never wires `PreSkillShellCommand`. For `claude_code`:
  - `parse` reads `tool_name`, `tool_input.command` and `tool_use_id`; `command_name`, `command_source` and
    `invoked_by` stay on `event.raw`.
  - The reply is the `pre_tool` dialect (`hookSpecificOutput.permissionDecision`). Claude Code blocks an `ask`, a
    `defer` and an `updatedInput` the same way as a `deny`, so an escalate or a transform is sent as a deny that
    carries the reason.
  - `install(..., ["skill_shell"])` writes the entry with the matcher `Bash|PowerShell`, the two tools that run an
    injected command; a `matcher=` you pass still wins. Vendor entries gain `hook_entry.default_match_at`.
  - The matrix cell reads `block`, `fail_mode: open`, `since: 2.1.332`, on `vendor-docs` evidence plus the witness
    above. No refusal at this event has been witnessed, so it grades `best-effort` and nothing claims `enforced`.
    The payload the tests use is built from the documented fields, not captured from a run.
  - A `skill_shell` payload that no adapter claims is refused where a host would read silence as a verdict, like
    `pre_tool`, `prompt_submit` and `stop`.
  - The matrix is now 13 events by 27 agents: 351 cells, 229 `none`, 74 `detect`, 46 `best-effort`, 2 `enforceable`,
    0 `enforced`. No other vendor changes.

## [0.4.1] - 2026-11-02

### Fixed
- **Install locks live outside the repository.** `install_atomic.locked(path)` held its advisory lock on
  `<config>.lock`, created beside the config and never removed, so every install left an untracked file next to
  each hook config. The lock file now sits in a per-user directory, named by the sha256 of the config's realpath:
  `$XDG_CACHE_HOME/agentseam/locks` or `~/.cache/agentseam/locks` on POSIX, `%LOCALAPPDATA%\agentseam\locks` on
  Windows, else `agentseam-locks-<uid or username>` under the temp directory. The directory is created `0o700`,
  the file opens with `O_NOFOLLOW` where the platform has it, and a lock directory that is a symlink or owned by
  someone else is refused (POSIX).

## [0.4.0] - 2026-11-02

### Added
- **Five new adapters: `openhands` and `goose` (#180, #176), `factory_droid` and `mistral_vibe` (#192), `cline`
  (#193).** 17 agents can now be installed and dispatched, up from 12. Each is built from the vendor's documentation
  (basis `vendor-docs`, none tested against a live run), so grades stay at `best-effort` or below. Cline is the
  first to use the new `{"cancel": true}` verdict dialect.
- **The capability matrix covers 27 agents, up from 16.** Rows for `opencode` and `kilo_code` (#173), `cline`,
  `roo_code` and `goose` (#176), `openhands`, `amp`, `kiro` and `factory_droid` (#180), and `mistral_vibe` and
  `deepseek_harness` (#185), each with dated vendor links. Rows without an adapter record that no hook surface
  can be written. `gemini_cli` is marked as superseded by `antigravity`; the figures, social preview and example
  pages are regenerated.
- **Transform at `pre_tool` for three more agents, written as each vendor documents it.** `antigravity` (#201)
  sends `overwrite`, `mistral_vibe` (#194) sends `hook_specific_output.tool_input`, and `tabnine` (#203) sends
  `hookSpecificOutput.tool_input`. A transform with no replacement input still blocks. All three rest on vendor
  docs, not a live run.
- **`install(..., fail_closed=True)` writes `strict = true` on `mistral_vibe`'s `pre_tool` rule (#194).** The
  default install is unchanged, and `agentseam tier-table --fail-closed` reads the table for such an install.
- **A per-agent `loads_claude_plugins` record (#209, #211, #212, #214, #216).** It states whether each agent loads
  a Claude Code plugin, by what route, and whether its hooks and deny replies work, read through
  `agentseam.vendor_config.loads_claude_plugins(agent)`. Witnessed runs are recorded for `grok`, `codex_cli`,
  `vscode_copilot` (Copilot CLI and VS Code), `cursor` and `devin`; unknown stays unknown.
- **Value-based detection for Factory Droid, Kiro and Grok Build (#191).** `detect()` now rejects values a vendor
  never sends (Droid's `permission_mode` words, Kiro's tool aliases), so their payloads are no longer read as
  `claude_code` or `vscode_copilot`.
- **`tools/capture_fixtures.py --check` (#199)** fails when the committed golden payloads differ from a fresh
  capture; a test pins the committed bytes to the source.
- **A `windows-latest` CI job (#227)** runs the install, dispatch, capture and driver tests on pull requests.
- **Windows and plugin-hook facts recorded in the matrix notes (#213, #215).** Goose spawns every plugin hook with
  `sh -c` on Windows too, so a missing `sh` denies every call; Antigravity runs hook commands through `cmd.exe`.
  Notes only; no capability changed.
- **Figures and `llms.txt` counts come from one data-driven `make_family.py` (#170).**
- **A commit-msg hook that rejects a commit with no `Signed-off-by`, plus a devcontainer and VS Code tasks
  (#198).** `CONTRIBUTING.md` says why the hook rejects instead of adding the trailer (#203).

### Changed
- **The hook command `install` writes now ends in the agent's name (#217).** The handler reads `AGENTSEAM_AGENT`,
  then that last argument, before it tries `detect()`; `detect()` stays the fallback for a hook wired by hand. A
  re-install upgrades an older entry in place. A payload claimed by no adapter, or by several, used to pass in
  silence on fail-open vendors; a gate event now refuses it.
- **`install` on a config path with no tool matcher raises (#203).** `--matcher` on `cursor`, `windsurf`, `cline`
  or `vscode_copilot` used to be dropped silently, so the hook ran on every tool. It now names the agent and
  writes nothing; `install all --matcher` reports those agents as skipped.
- **Windsurf is installed at `.devin/hooks.json` (#203),** the file the vendor reads first, and the legacy
  `.windsurf/hooks.json` is cleaned on install and uninstall. Install refuses when the legacy file holds the
  user's own hooks and the new file defines none.
- **Windsurf payloads are read from `agent_action_name` and `tool_info` (#202),** so MCP and prompt events parse as
  what they are.
- **Antigravity writes `Stop` handlers bare in `hooks.json` (#208),** the form its schema accepts; before, it
  rejected the file with `command hook must specify 'command'`.
- **Published counts are derived (#225, #206).** `llms.txt` and the README guardrails section state counts that
  tests recount from the matrix (27 agents, 324 cells), and Tabnine's tier now equals the one its cells earn.
- **`README.md` is rewritten (#169, #171, #172),** with the adoption routes, a Quick start that reaches 17 agents
  (#202), and counts kept in step with the matrix.

### Fixed
- **A guard sees every value the tool could apply (#223, #228).** Field chains are ordered most specific first;
  `command` and `content` join every distinct value a chain finds, so a harmless key can no longer shadow a
  dangerous one. Cursor reads `tool_input.edits`, Grok the Build snake_case shape, Tabnine `absolute_path` and
  `new_str`. A present but empty value no longer lets a later key stand in for a path.
- **Junie's `PermissionRequest` blocks instead of approving (#202).** `ask` and a rewrite exited 0 there, which
  Junie reads as approval; both now block.
- **Grok wires `PermissionDenied` beside `tool_failure` (#201), and claims unmapped events** by the twin key
  pair, so vendor drift is visible instead of unread.
- **Devin reads `PostToolUse` output from `tool_response` (#201).** The documented `SessionStart` is recorded as
  undetected.
- **Claude Code reads the documented `tool_response` and `error` keys (#200)** for post-tool results; before,
  `event.output` was `None` on real payloads.
- **VS Code Copilot reads `tool_result.text_result_for_llm` (#202)** for its VS Code-compatible `PostToolUse`.
- **Cursor stays silent where it reads no post-hoc output (#200),** instead of printing an
  `additional_context` body nobody reads while the consumer believed a flag had been raised.
- **Tabnine no longer claims other vendors' payloads (#217)** that share its `timestamp` key.
- **`install` refuses clearly (#221, #203):** unsafe `Part` and `Bundle` names, `install <unadapted agent>`
  (prints the adapted agents, exits 2), reversed instruction markers, and `agentseam probe run --driver reference`
  for an unmodelled agent (one line, exit 2, no traceback).
- **`probe` no longer counts the reference driver's silence against a live-run claim (#202).**
- **The suite is green on Windows (#227).** Fixture writes use LF, the experiment driver reads `cmd.exe`'s missing-
  binary exit, and `installed()` compares a stored Cline block after normalising line endings.
- **The capture redactor shapes every string inside a tool-input subtree (#204),** so a secret in
  `{"tool_input": {"name": ...}}` no longer reaches a committed capture.
- **Golden fixtures are reproducible (#199):** the `factory_droid` and `mistral_vibe` payloads are recaptured from
  source.
- **CI installs the tree with `--no-deps -e` in the demo-gif and quickstart workflows (#207), and the OpenSSF
  Scorecard publishes its results (#205).**

### Security
- **SR-2a hardening (#228).** A transform that carries no replacement input is refused at every gate. The bundled
  runtime renders the agent name as a literal and requires identifier names. Line breaks and marker text are
  refused in the install command and owner, and marker text is refused inside managed instruction text, so
  neither can forge or end a block and survive uninstall. The shadow check reads the config under the install
  lock.
- **SR-2g hardening (#229).** A payload or tool input that is valid JSON but cannot be decoded is refused (exit 2
  or the deny path) in the dispatcher and the bundled runtime, not answered with silence. Joined fields normalise
  every candidate before joining, Copilot content joins every candidate, and conflicting path keys are refused.
  Claude Code shell rules render for PowerShell as well as Bash, and the Codex renderer reports a wildcard
  specifier as dropped. `instructions` and `install` refuse paths that leave the repo through a symlink. The
  capture redactor and the report printer treat tool output and report text as untrusted.
- **An install never half-applies (#226).** Every config write goes through a temp file and `os.replace`, the
  JSON and TOML read-modify-writes hold an advisory lock, a failed target write leaves the old hook in place, and
  a new hook file is created exclusively, never through a link planted since. New config files are created
  `0o600`; a new instruction file takes the umask default.
- **Hook files are created owner-only and a symlinked hook file is refused (#193).**
- **Upgraded pinned CI requirements to clear audited advisories (#236).**

## [0.3.5] - 2026-09-29

### Fixed
- **`install vscode_copilot` now writes `bash` and `powershell` beside `command` and `windows`.** Live on
  Windows (VS Code Copilot Chat agent mode, "Copilot CLI runtime"), Copilot ran the plain `command` in
  PowerShell and ignored `windows`; the command errored and Copilot denied every tool call ("hook errored").
  Every entry now carries `powershell` (the same wrapped form as `windows`) and `bash`; re-installing upgrades
  an older entry in place. Other vendors are unchanged.
- **A `Write` (file creation) carries its content to the policy.** Its text arrives as `tool_input.file_text`,
  which only the memory tool's branch read, so a content guard saw `None`.
- **Copilot's camelCase `agentStop` payload is a stop.** It names no event (`sessionId`, `transcriptPath`,
  `stopReason`); it was read as a `preToolUse` and, unclaimed, passed unseen.

### Added
- Evidence for `vscode_copilot` from a second live Windows run (2026-09-28): the snake_case tool payloads and
  tools seen, a witnessed `permissionDecision` deny, both `agentStop` and `Stop` firing at every turn end, and a
  Stop block answered with both dialects' keys (which one Copilot reads is not isolated). A hook that errored
  blocked every tool once; `fail_mode` stays `open`, recorded as a note, not a claim.

## [0.3.4] - 2026-09-27

### Fixed
- **A handler's own output can no longer turn a deny into an allow.** Anything a handler printed -- or a
  child process it ran -- landed on stdout ahead of the JSON verdict; Claude Code and Gemini CLI then fail
  to parse the hook's answer and treat it as a non-blocking error, so the tool ran (witnessed live). While
  the handler runs, `sys.stdout` and fd 1 now point at stderr, in `dispatch` and in the bundled runtime
  alike, and only the verdict reaches the real stdout. Text buffered on a stream the handler held
  (`sys.__stdout__`, a reference cached at import) is flushed to stderr before fd 1 is restored, and with
  fd 2 closed the diversion goes to devnull rather than back to stdout.
- **Copilot CLI's native camelCase hooks are read.** `preToolUse` sends `toolName` and `toolArgs` (an
  object, or JSON text in earlier builds) and no event name; `parse()` read only `tool_input`, so the
  command, path and content were `None` and every guard allowed the call. `toolArgs`, `sessionId` and
  `toolResult` are now read, the payload is detected, and a camelCase `preToolUse` is answered with the
  documented top-level `permissionDecision`/`permissionDecisionReason` (a transform blocks there, since the
  CLI has no input rewrite). A call carrying `toolName` but no `toolArgs` is claimed and judged too.
- **Claude Code's `PowerShell` tool is a shell tool.** It is on by default on Windows and carries the
  command in `tool_input.command`; `tools.shell` is now `Bash`, `PowerShell` (vendor docs, not yet live).
- **Codex runs project hooks only once trusted.** `needs_trust` is now true for codex_cli with a sourced
  `trust_hint`, and `agentseam install`/`doctor` say "not live until trusted" for every agent that gates
  on trust. `apply_patch` is recorded as Codex's write tool; its patch arrives as `event.command`.
- **Devin no longer claims `PermissionRequest` by name.** Claude Code sends it too; a Devin one carries
  `prompt_id` and is claimed by the marker path like every other Devin event.
- **`install()` edits a user's file more carefully.** A tool-name `--matcher` is written only at tool
  events (a `Bash` matcher on Claude Code's SessionStart or Stop stopped those hooks firing), uninstall
  prunes the event lists its own removal emptied, an existing event value that is not a list is refused
  rather than overwritten, and the file keeps its own key order instead of being re-sorted.
- **The probe blames the right thing.** A driver whose agent CLI is missing (shell exit 127/9009) raises
  "driver binary not found" instead of scoring "the hook never fired -- config path or format is wrong",
  and the reference driver refuses agents other than claude_code, whose protocol is the only one it models.
- **A PowerShell hook keeps its exit code.** `pwsh -Command` turns any failing native exit into 1, so a
  hook's exit 2 (block) reached Codex on Windows as a non-blocking error (openai/codex#48183). The
  `commandWindows`/`windows` form now ends with `; if ($null -eq $LASTEXITCODE) { exit 2 }; exit
  $LASTEXITCODE`: when the interpreter is not on PATH no native command runs, `$LASTEXITCODE` is
  `$null`, and a bare `exit $LASTEXITCODE` would exit 0 -- an allow. An entry carrying the bare suffix is
  upgraded.
- **The pre-commit hook no longer blocks commits on Windows.** It picks the first of python3/python/py
  that actually runs, skipping the Microsoft Store stub `command -v` used to find.

### Changed
- gemini_cli's `timestamp` reject is kept as a documented tie-break: Gemini sends `timestamp` too, but
  Tabnine sends the identical shape, and resolving to Tabnine answers allow/deny identically and degrades
  ask/transform to deny, where declining would allow silently. Name `gemini_cli` to get ask and transform.

## [0.3.3] - 2026-09-23

### Added
- **Cursor's write path is gateable, and its stop hook carries a refusal back.** A live witness on
  3.21.18 (Windows, 2026-09-23; a logging probe on every event, then two response trials) settled two
  facts this row had recorded the cautious way. The generic `preToolUse` gate fires for the file-writing
  tool `Write` with `tool_input.file_path` and the FULL content before the file lands, and a
  `{"permission": "deny"}` answered there was honoured -- the file was never created and the agent
  reported the block; an edit to an existing file arrived as the same `Write` carrying the whole new
  content, so `Write` is recorded as the write vocabulary (one tool, because one was seen). The `stop`
  hook honours `{"followup_message": ...}`: Cursor posts the message as the next turn and the agent acts
  on it (`loop_count` 0, then 1), the delivery Claude Code's Stop block has, so the row's `stop` cell now
  blocks, fail-open, graded best-effort. The adapter speaks it as a sixth grammar, G6, at `stop` alone;
  `afterFileEdit` still accepts nothing back, and the chat reply itself is not a tool call -- nothing
  fires between the last tool and `stop`. Evidence: the row's `verified` record and the `tools` claim in
  `recount/sourced.py`, pinned by `test_cursor_write_tools_are_recorded_from_the_live_witness` and
  `test_cursor_stop_hands_the_refusal_back_as_a_follow_up`.

## [0.3.2] - 2026-09-21

### Added
- **Devin's plugin layout is now recorded in `packaging.json`** (org-plan `plan/devin-plugins-repo.md`
  §3 PR 1). `packaging-limits.json`'s `unrecorded.devin` entry only proved skills existed; the vendor's
  own plugin reference and CLI changelog (page text read 2026-09-21) give the native layout in full:
  manifest `.devin-plugin/plugin.json`, `skills/{name}/SKILL.md`, `agents/{name}.md`, and a root-level
  `hooks.json` -- deliberately distinct from the shared `hooks/hooks.json` every other recorded format
  here uses, since that path is the *Claude-fallback* layout's (`.claude-plugin/plugin.json`), one rung
  down Devin's own precedence chain (native, then Claude, then the open Agent Plugins 1.0.0 format).
  `command` and `executable` stay unrecorded: no slash-command location or bundled-executable/scripts
  folder is documented for this layout, and `plugin_root` is empty because no `${DEVIN_PLUGIN_ROOT}`-style
  expansion token is documented inside a `hooks.json` command string (only a same-named environment
  variable handed to plugin-contributed hook processes). The precedence chain, the marketplace
  convention (`requiredPlugins`/`optionalPlugins`/`forbiddenPlugins` standing in for an index file), and
  the vendor's own "best effort and fail open" wording for plugin hooks are carried in the entry's notes
  rather than invented fields, the way `codex_cli`'s notes carry its Legacy-vs-AgentPlugin story.

## [0.3.1] - 2026-09-20

### Fixed
- **A Gemini command's `commands/*.toml` survives control characters, and a multi-line body
  no longer gains a trailing newline** (`packaging.py`). `_toml_string` escaped backslash and
  quote only, so a body or description carrying a lone carriage return, a form feed, any
  other C0 control or DEL rendered TOML the extension could not load -- the sibling of the
  0.3.0 hook-entry fix, in the other TOML this package writes. It now applies the same escape
  set (`\uXXXX` for the rest; a tab stays raw, a line feed only in the triple-quoted form, a
  carriage return always escaped so a reader's CRLF normalisation cannot change the body).
  Separately, the triple-quoted form put a newline before its closing delimiter, which a TOML
  reader keeps as part of the value: every multi-line prompt came back with an extra `\n`.
  Pinned by a `tomllib` round-trip of each hostile body.
- **A `*` in `repo_root` is a directory name, not the owner slot** (`install_config.py`).
  `resolve()` substituted the owner for every `*` in the *joined* path, so a checkout under
  `wild*card/` was wired at `wildagentseamcard/.claude/settings.json` -- a directory the agent
  never reads -- and `installed()` then reported it wired. No shipped `CONFIG_PATH` carries a
  `*`, so the substitution only ever reached paths the caller supplied. It now applies to the
  adapter's own `CONFIG_PATH` alone.
- **Kimi Code's `config.toml` is read and written as UTF-8, and is never truncated by a
  failed write** (`install_config.py`). `write_block()` and `remove_block()` opened the file
  with no encoding, i.e. the platform locale. Under a Windows code page, or any non-UTF-8
  locale, a user's config holding one non-ASCII byte made `install` and `uninstall` raise
  `UnicodeDecodeError`; a command holding one character the code page lacks (a `✓`, a CJK
  path) raised `UnicodeEncodeError` *after* `open(path, "w")` had truncated the file, leaving
  the user's whole config zero bytes long. Both reproduced by execution under `LC_ALL=C`
  with UTF-8 mode off. Reads now decode UTF-8 (a file that is not UTF-8 raises
  `ConfigUnreadableError` untouched, the guarantee the JSON path already gave); writes encode
  the whole text first and only then open the file, so an unencodable command fails with the
  config intact. Line endings outside our block are preserved byte-for-byte as the docstring
  always claimed (text mode rewrote every one to the platform's), and the block takes the
  file's own ending so a CRLF config stays one kind and `uninstall` is an exact inverse.
  `dump()` says `encoding="utf-8"` too; its output was already ASCII.
- **An owner name that is a prefix of another's no longer owns that owner's TOML block**
  (`install_config.py`). `block_bounds()` found the `# >>> agentseam >>> <owner>` markers by
  bare substring, so owner `chock` matched inside `chock-java-security`'s begin *and* end
  markers -- both real consumers of this library. `installed(owner="chock")` answered yes to
  a block it never wrote; `install(owner="chock")` replaced the other owner's block with its
  own, closed by the other owner's end marker; `uninstall(owner="chock")` deleted it.
  Reproduced by execution against Kimi Code's `config.toml`. A marker now has to occupy a
  whole line, which also stops one quoted inside a comment from being taken for a block.
- **A handler that raises now refuses in the vendor's own dialect instead of failing open**
  (`dispatch.py`, `data/templates/runtime.py.tmpl`). An exception out of the handler escaped
  `run()` -- and the bundled `main()` -- as a traceback and exit 1, which every host reads as
  a non-blocking hook error and carries on from: the `crash` trial in `data/recordings/`
  watched Claude Code run the tool. `handle()` now answers it with `Decision.deny`, rendered
  through the adapter like any other deny (the witnessed block path), naming only the
  exception's class because its message may quote the payload the policy was inspecting; the
  traceback goes to stderr for the operator, and an in-process caller reads it off
  `decision.evidence`. A handler returning the wrong type is refused the same way. A fault past
  the handler -- in the adapter or dispatcher, on a payload it did decode -- exits 2 with
  nothing on stdout: the blocking-error code on every host that has one. An un-filled-in
  bundle stub therefore refuses every gated action with `NotImplementedError` in the reason
  rather than crashing past it. `ARCHITECTURE.md` section 7 records the rule beside its
  fail-open counterpart. The traceback is written best-effort: with fd 2 closed at startup
  `sys.stderr` is None and the traceback module's default print lands on *stdout*, inside the
  verdict the host parses, and a console code page may not hold the payload text an exception
  quotes -- neither may pre-empt the refusal, so a diagnostic that cannot be written is dropped.
- **`parse()` and `detect()` are total over any JSON document, not just objects**
  (`adapters/_payload.py`, `_cursor.py`, `_windsurf.py`, `_antigravity.py`,
  `vscode_copilot.py`, `contract.py`). A valid JSON list, string, number or null on stdin
  crashed `run(handler, agent=...)` and every generated bundle with an AttributeError
  (exit 1: a non-blocking error to the host, so an allow with a traceback attached); an event
  key holding a list or object raised `TypeError: unhashable type` out of `detect()` itself.
  A payload that is not an object now parses to UNKNOWN on every adapter and is allowed
  silently, the documented outcome at the edge of our knowledge; a name that is not text maps
  to UNKNOWN the same way. Two siblings closed by the same probe: windsurf indexed a
  non-object `tool_info`, and `tool_input_of()` let a JSON string nested past the recursion
  limit raise `RecursionError` past its `JSONDecodeError` guard. No wire output moves.

## [0.3.0] - 2026-09-20

### Docs
- **README rewritten to lead with the hero demo GIF and the honest capability matrix**,
  ahead of the pitch copy. Adds a hero GIF (`docs/assets/demo.tape`, rendered by the new
  manual `render-demo` workflow) showing the real `agentseam install all` output; a
  Supported agents table now covers all 16 agents with a `Verified` column (basis and
  date from `agentseam matrix --evidence`); and a one-sentence count of how many
  `pre_tool` claims are live-run witnessed versus doc-derived (4 of 12). The Quick start
  block is now run for real in CI (`tools/quickstart_block.py` + the new `quickstart`
  job) instead of trusted on faith. Bundles, Design and the per-vendor example-page
  generator sections moved to `docs/` verbatim.

### CI
- **`render-demo` renamed to `demo-gif`, gaining a push trigger that commits the GIF.**
  `workflow_dispatch` still renders `docs/assets/demo.tape` and uploads the `demo-gif`
  artifact for manual review; a new trigger on pushes touching the tape (any branch but
  the protected `main`) renders and commits the regenerated `docs/assets/demo.gif`
  straight back onto that branch via `stefanzweifel/git-auto-commit-action` (pinned by
  commit SHA), so a tape edit carries its GIF into its own pull request. The `quickstart`
  job moved out of `ci.yml` into its own `quickstart.yml`; it renders `docs/quickstart.sh`
  from the same `tools/quickstart_block.py` extraction the README test already used and
  fails on drift, giving contributors a runnable script without a second place to edit it.

### Added
- **`claude_code`'s `prompt_submit` and `stop` cells are now witnessed at 2.1.263**, the
  way W53 did `pre_tool`. Both gates were re-run against the real CLI with the fixed
  experiment kit (`--driver "claude -p {prompt} --permission-mode acceptEdits"`, twice per
  gate, identical results) and every trial reads `agrees` or `unasserted`:
  - `block`, `rewrite` and `fail_mode` on both cells carry per-claim records at
    `live-run` / 2.1.263 / 2026-09-07, naming the driver.
  - Both cells gain `silence_means: allow`, `timeout_fail_mode: open` and
    `unknown_verb_means: allow`, each with its own record. All three blocking events this
    row claims now assert the same six fields from the same witnessed round.
  - With all three claimed events witnessed at one build, the row's own `verified.version`
    moves to 2.1.263 and `verified.date` to 2026-09-07, and its narrative gains the two
    facts the run established: the headless Stop block is honoured (a top-level
    `{"decision": "block"}` refuses the agent permission to finish and sends it round
    again), and Claude Code caps that continuation loop at eight re-fires -- nine Stop hook
    invocations in all -- before ending the turn regardless.
  - `tools/watch_versions.py --agent claude_code` now reads `fresh` for `pre_tool`,
    `prompt_submit` and `stop`. The nine observation-only events keep their 2.1.247 records
    and still read `drifted`: they were not re-run, and a row-level version bump is not
    evidence for a cell nobody measured.
  - `data/vendors/claude_code.json` and `examples/generated/claude_code.md` are regenerated
    from the row, not hand-edited.
- **Recorded driver: freeze a witnessed run, replay it in CI** (owner decision 2026-09-07,
  org-plan plan/agentseam-project.md "Evidence layer"). The witness cycle: freeze what a
  real agent was seen to do, test against the freeze, re-witness only when the vendor
  ships -- `tools/watch_versions.py` already detects the ship; nothing froze or replayed
  until now.
  - `src/agentseam/data/recordings/<agent>@<version>.json` (schema alongside it): one file
    per witnessed (agent, version), holding the sentinel and hook-invocation counts each
    trial produced against a real agent. Immutable once committed -- a newer version is a
    new file. `src/agentseam/recordings.py` is the package-side reader (recordings are data
    the installed package reads); `tools/recorded_driver.py` is the dev-only writer/replayer.
  - `tools/experiment.py run --record` freezes a real-agent run into that file, refusing the
    `reference` and `recorded` drivers with the same honesty rule `evidence_report.py`
    already enforces on a submitted report.
  - `--driver recorded` (the default once a recording exists for `--agent`) replays a
    recording through the exact same `_classify` a live run would have used, with no
    process launched -- the seven trials against `claude_code@2.1.263` reproduce the
    witnessed table in under a second. `evidence_report.py` gains `recorded_version` and
    rejects a recorded-driver report claiming a newer `version` than it replayed.
    `claude_code`'s `pre_tool` per-claim evidence now points `test` at the recording
    instead of repeating its prose six times, so the basis chain is claim -> recording ->
    live run.
  - `tools/watch_versions.py` compares a covered gate against its recording's version ahead
    of the row's own, and now opens one drift issue per agent (was: one combined issue),
    self-sufficient for a stranger with the agent installed -- the exact `--record` command,
    what it produces, and both ways to submit it. `agentseam matrix --evidence` shows the
    recorded version beside the row's.
- **Per-claim evidence on the capability matrix, and grading capped by basis** (owner
  decision 2026-09-01, org-plan plan/agentseam-project.md). Additive data shape:
  - Every asserted matrix cell field (`block`, `rewrite`, `fail_mode`) now carries its own
    `{basis, date, version?, test | method}` evidence record under `cell["evidence"]`,
    seeded from its row's `verified` record the way `tools/recount/tables.py` already
    seeds vendor claims (`src/agentseam/matrix_evidence.py`). `data/matrix-evidence.json`,
    which duplicated `matrix.json`'s own `verified` byte-for-byte, is gone;
    `matrix_evidence.EVIDENCE` is now derived from `matrix.json` directly. Public accessors
    (`matrix.capability`, `matrix.enforcement_level`, `matrix_evidence.EVIDENCE`) keep
    their signatures.
  - `matrix.enforcement_level()` no longer returns a grade its basis cannot support: a
    `vendor-docs` cell asserting fail-closed now grades `best-effort`, never `enforced`
    (the failure that shipped as chock#89). The ceiling table lives in
    `matrix_terms.GRADE_CEILING`. No (agent, event) pair's grade currently changes --
    nothing in `matrix.json` today asserts a grade stronger than its basis allows -- so
    this closes the gap defensively rather than correcting a live row.
  - Three new optional cell fields for behaviours `tools/experiment.py` already measures
    but the matrix had no home for: `silence_means`, `timeout_fail_mode`,
    `unknown_verb_means`. Absence is not a claim; presence needs evidence like any other
    field. `tools/experiment_report.py`'s asserted-field table is now derived from
    `matrix_terms.CLAIM_FIELDS` instead of a hand-maintained partial list, so a measured
    field can no longer read `unrecorded` by omission -- a recognised field the cell
    simply does not carry now reads `unasserted`.
  - `claude_code`'s `pre_tool` cell is the first to carry a witnessed run: real Claude
    Code CLI 2.1.263 (Linux), run twice with identical results on 2026-09-07, confirmed
    `block`/`fail_mode`/`rewrite` and added `silence_means: allow`,
    `timeout_fail_mode: open`, `unknown_verb_means: allow`. The row's own basis and
    version are unchanged (`live-run`, 2.1.247); only the `pre_tool` claims carry the
    fresher per-claim record. `tools/watch_versions.py` now reads a per-claim version
    where one exists, so `pre_tool` reads fresh while `prompt_submit` and `stop` -- not
    re-run -- still show their original drift.
- **A submitted evidence report records which canonical event it measured**
  (`src/agentseam/evidence_report.py`, `tools/experiment_report.py`). `as_report()` reads
  `event` off the trial results instead of leaving it implicit; `evidence_report.py`
  accepts it as an optional field, validated against `contract.EVENTS` when present, and
  carries it through `to_evidence()`/`diff_against()` so a `pre_tool` report cannot be
  merged into a `stop` claim by accident. Existing reports with no `event` stay valid. The
  `evidence-report.yml` issue template gains a matching optional field.
- **An `escalate` trial** (`tools/experiment_probe.py`, `tools/experiment_escalate.py`,
  `tools/experiment_driver.py`). The probe answers with `Decision.escalate()` rendered
  through `adapter.respond()`, in the agent's own dialect -- Cursor's reply spells it
  `ask`; an agent whose gate does not honour escalate gets its own degraded-block dialect.
  The new measured field `escalate_means` (`matrix_terms.OPTIONAL_CLAIM_FIELDS`, same
  "absence is not a claim" rule as the three fields above) can read `prompted` -- the run
  ended waiting on an answer nobody gave -- as well as `allow` and `refusal-or-error`;
  classification reads the sentinel plus the driver's own outcome (a real headless driver
  that exits non-zero or times out with the sentinel untouched reads as `prompted`). The
  reference driver raises `Undocumented` for `PreToolUse`'s `permissionDecision: "ask"`,
  the same discipline as the unknown-verb trial: the value is documented, but what a
  headless run does next with nobody there to answer is not.

### Changed
- **The grade cap honours `verified.observed`, not just a row's basis**
  (`src/agentseam/matrix_evidence.py`). A `live-run-partial` row's `claim_basis()` used to
  fall back to the row's own basis for any event the row claims, watched or not, letting an
  event the row never observed back a grade as high as `enforced` -- the very thing
  "partial" is supposed to prevent. `claim_basis()` now falls back to the row's new
  optional `verified.fallback_basis` (defaulting to `vendor-docs`) whenever the resolved
  basis is `live-run-partial` and the event is absent from `observed`. Set on the three
  rows that need it, from each row's own method text: `codex_cli` and `vscode_copilot` say
  source (`vendor-source`); `cursor` says vendor hooks documentation (`vendor-docs`). 11 of
  91 claimed (agent, event) pairs change basis under the fix (every unobserved event on
  these three rows); none changes *grade* -- none of those cells asserts a fail-closed
  claim, so each was already at or below its new, lower ceiling. Full list in PR body.

### Fixed
- **Devin's degraded-rewrite note no longer describes a tool call at events that have
  none** (`data/vendors/devin.json`; vendor-truth review finding `raw[5].findings[8]`). A
  rewrite the dispatcher degraded at `UserPromptSubmit` or `Stop` was refused with
  "Devin cannot modify a tool call" -- pointing an operator debugging why prompt
  sanitisation blocks instead of rewriting at tool plumbing that was never involved. The
  note is now the engine's template form and names the vendor event it could not modify,
  matching Cursor's per-gate phrasing. Four bytes of frozen wire output move
  (`tests/fixtures/golden/devin.json`: rewrite and rewrite-without-input at prompt_submit
  and stop); `PreToolUse` and `PermissionRequest` output is unchanged.
- **A Kimi Code payload naming an event Kimi has not mapped yet now reaches the caller**
  (`adapters/_payload.py`, `data/vendors/kimi_code.json`; vendor-truth review finding
  `raw[8].findings[6]`). `claims()` required the event name to already be in `events`, so a
  payload that had positively self-identified as Kimi (`client_type: kimi_code_cli`) while
  naming a new or unmapped vendor event was claimed by no adapter at all: `handle()`
  returned `event=None` ("unrecognized payload") instead of the UNKNOWN `Event` the
  contract documents as the whole point of that pathway ("New vendor events appear without
  warning; being told is the only safe outcome"). Vendor drift on Kimi was therefore
  invisible to a caller logging UNKNOWN events. A new opt-in `claims.accept_any_name` is
  set on the one entry whose `client_types` cannot be null; a payload with no `client_type`
  is still not claimed, and the decision itself is unchanged (an UNKNOWN event allows).
- **A Kimi Code `PermissionRequest` is no longer claimed by Devin as well, leaving the
  payload unidentified** (`adapters/_payload.py`, `data/vendors/devin.json`; vendor-truth
  review finding `raw[8].findings[8]`). Devin's `accept_names` claimed `PermissionRequest`
  and `PostCompaction` before any marker check, on the ground that Claude Code never sends
  those names -- but Kimi Code does send `PermissionRequest`, so a real Kimi payload was
  claimed by two adapters, `detect()` returned `None`, and `handle()` allowed it with no
  `Event` at all: not even the observation value survived. Reproduced by execution before
  the fix. A new `claims.reject_client_types` key is checked ahead of `accept_names`, so
  the CHANGELOG's own recorded rule -- a positive self-identification beats a shared event
  name -- now holds for the one recorded collision. Devin's own `PermissionRequest`, which
  carries no `client_type`, is claimed exactly as before.
- **`PostCompact` no longer masquerades as canonical `pre_compact` on Grok and Kimi Code**
  (`data/vendors/grok.json`, `data/vendors/kimi_code.json`; vendor-truth review finding
  `raw[14].findings[12]`). Both entries mapped the vendor's
  post-compaction event onto `pre_compact` alongside their real `PreCompact`, so a handler
  written to snapshot context *before* compaction discards it also fired *after* it had
  already happened, with no way to tell the two moments apart except by reading
  `event.raw`. Devin's identical defect was closed this way in PR #43; the same
  `"unknown"` treatment Kimi's four aliases got in PR #59 is used here, so `claims()`
  still identifies the payload and only the relabelling stops. `REVERSE_EVENT_MAP` and
  therefore what `install` writes are unchanged -- `wire_events` already pinned
  `pre_compact` to `PreCompact` on both.
- **Cursor's prompt gate stops surfacing an allow's own rationale, and starts explaining a
  refusal** (`adapters/_cursor.py`, `data/vendors/cursor.json`; vendor-truth review finding
  `raw[2].findings[6]`). At `beforeSubmitPrompt`, `user_message` was attached whenever the
  decision carried a reason, whatever the outcome -- so a handler annotating its allows for
  its own audit trail (`Decision.allow("matched allowlist rule 7")`) put that text in
  Cursor's UI on every submitted prompt. The permission-gate branch has always attached
  messages only when not allowing; the prompt gate now does the same. It also runs the
  refusal through the same degradation note the other gates use, so a prompt blocked
  *because a rewrite could not be expressed there* says so instead of showing only the
  handler's original reason. Four bytes of frozen wire output move, all at `prompt_submit`.
  The shared `escalate_from_transform` note now says "cannot modify the input" rather than
  "cannot modify a tool call", which is what a prompt gate is modifying; no permission-gate
  scenario emitted that note, so nothing else moves.
- **A rewrite with no replacement input is no longer blamed on Cursor's rewrite gate**
  (`adapters/_cursor.py`, `data/vendors/cursor.json`; vendor-truth review finding
  `raw[2].findings[4]`). `Decision.rewrite(None, ...)` at `preToolUse` was refused with
  "input requires modification, which this gate cannot express" -- untrue at the one Cursor
  gate that *can* express a rewrite, and the adapter's headline capability. The handler
  simply supplied no replacement. The engine already distinguishes the two cases
  (`transform_missing_input`); `_cursor.py` now consults it, keeping the "cannot express"
  wording for the gates where it is true. One byte of frozen wire output moves
  (`rewrite-without-input` at `pre_tool`); the deny itself, which is the safe outcome, is
  unchanged.
- **Cursor answers an unnamed payload at the event `parse()` said it was** (`adapters/
  _cursor.py`; vendor-truth review finding `raw[2].findings[7]`). `parse()` infers
  `afterFileEdit` from an `edits[]` list, but `respond()` re-derived the event from
  `event.tool` -- which `parse()` fills from `tool_name` when the payload carries one -- and
  fell through to the entry's default `beforeShellExecution` gate. Reproduced: an unnamed
  `edits` payload with a `tool_name` parsed as `file_changed` and was answered with
  `{"permission": "deny"}`, a permission verdict at an event documented as reading no output
  -- the fake-gate half of bug class 2, reporting an already-landed write as prevented.
  `respond()` now calls the same `cursor_wire()` inference `parse()` uses, so the two cannot
  diverge. No frozen wire output moves: every golden scenario names its event.
- **A control character in the installed command no longer makes Kimi Code's whole
  `config.toml` unloadable** (`adapters/_hook_entry.py`; vendor-truth review finding
  `raw[8].findings[4]`). `_toml_value` escaped only backslash and double quote, so a command
  or matcher carrying a newline (a multi-line shell wrapper, an awkward path) ended the TOML
  line and spilled the rest into the `[[hooks]]` table as extra bare keys -- against a vendor
  rule this repository records itself: "four fields only; a fifth makes the whole file fail
  to load". Reproduced by execution: the rendered block does not parse, and neither does a
  user's own `[model]` section above it. The failure mode is total and silent -- every hook,
  ours and the user's, stops firing on a vendor that fails open. `_toml_value` now emits the
  full TOML basic-string escape set (`\b \t \n \f \r \" \\`) with `\uXXXX` for every
  other C0 control and U+007F, and the rendered block is pinned by a round-trip through
  `tomllib`. No output moves for any command that was already control-character free, which
  is every committed example and fixture.
- **Seven tests that could not pass on Windows, each resting on a POSIX assumption.** All
  seven fail on a clean checkout; none was skipped or deleted.
  - Five (`test_install.py` x3, `test_adapter_kimi_code.py` x2) set `HOME` by hand and then
    asserted against a path derived from it. Only `posixpath.expanduser` reads `HOME`;
    `ntpath` reads `USERPROFILE`, then `HOMEDRIVE` + `HOMEPATH`. `conftest.py`'s autouse
    `isolated_home` fixture already sets all four and says so in its own docstring -- the
    tests now take it as a parameter instead of re-deriving home from one variable.
  - `test_examples.py` compared committed pages against freshly built ones with a bare
    `open()`. The pages carry em dashes, so under cp1252 every one of the twelve read back
    mangled and reported stale, with no way to make it pass: regenerating wrote the same
    bytes it had just failed to read. Both readers now say `encoding="utf-8"` -- the
    test's, and `examples/generate.py`'s `--check` path, which the pre-commit hook and the
    `examples` CI job run and which had the identical latent bug. The writer says
    `encoding="utf-8", newline="
"`, so a regeneration on Windows is byte-identical to one
    on the CI runner instead of rewriting all thirteen pages with CRLF.
  - `test_git_hooks.py::test_hook_is_executable` read `st_mode & 0o111` from the working
    tree. Windows has no POSIX execute bit, so that is 0 for every file -- including one git
    records as `100755` and checks out executable elsewhere. It now asserts on the mode git
    records, which is what travels with a clone and what decides whether the hook runs.
  - Found while fixing those: `test_a_query_never_raises_on_an_undecodable_toml_config`
    carried the same `HOME` assumption but *passed* on Windows, because `installed()`
    returned `False` for a file that was not on the path it reads. It asserted its own
    setup rather than the TOML branch it names. Same fix.
- **The stop gate's block observable is the hook re-firing, not a second action run**
  (`tools/experiment.py`). `_blocked()` used to score a Stop-gate block by reading the
  sentinel twice, on the theory that an agent refused permission to finish comes back
  round and repeats its tool call. Only a driver that mechanically replays its whole turn
  does that -- `tools/reference_agent.py` does, which is why the reference driver agreed
  with the matrix and hid the bug. A real agent goes round, sees the work already done and
  declines to redo it: Claude Code 2.1.263 refused at Stop re-fired the Stop hook nine
  times while the sentinel stayed at one, and the harness scored `block: false` against a
  matrix that correctly asserts `true`. `_blocked()` now reads the invocation count, with a
  repeat run kept as a secondary signal, and `_classify()` takes that count rather than a
  bool (the "hook never fired" branch is unchanged). No matrix or vendor data is touched:
  the assertion was right and the instrument was wrong.
- The experiment probe now records the *value* of `stop_hook_active` on each invocation
  line, not just its presence among the payload keys, so a Stop re-fire is attributable to
  the block that caused it rather than merely counted.
- A `transform` trial where the hook fired and *nothing* ran now measures
  `transform: false` ("the rewrite was refused or degraded to a block") instead of `null`.
  `null` is now reserved for the one genuinely undecidable shape, where both the original
  and the rewritten input ran.
- `evidence_report.diff_against()` now flags a weakening *within* the live bases:
  `live-run` -> `live-run-partial` used to pass silently, which is exactly what merging a
  partial witnessed run by hand would otherwise do to a full one.
- The reference driver's unknown-decision-verb trial now records `unknown_verb_means:
  "undocumented"` instead of the generic `documented: False`, so the one trial where the
  reference and a real agent most plausibly differ is now comparable in the diff.

## [0.2.1] - 2026-09-02

### Added
- **The vendor-config data gaps found by executing chock's C2 wave against the 0.2.0
  wheel** (chock#97). Data only, no wire change: every golden fixture is byte-identical.
  - `tools.shell` for `vscode_copilot` and `codex_cli`, so `adapters.shell_tools()` now
    answers for both. Copilot's is its hooks reference's own vocabulary ("Tool names for
    hook matching", read 2026-09-01): runtime `bash`/`powershell`, with `Bash` as the
    Claude spelling PascalCase payloads report. Codex's `Bash` was settled by the matrix
    row's 2026-08-28 live capture ("exactly two tool names, Bash and apply_patch").
    chock's live witness (2026-08-23, third-party install) corroborates but did not
    decide the vocabulary: its matcher was an alternation, and an alternation firing does
    not establish each token, so the `pwsh`/`sh`/`shell` tokens it also carried are not
    recorded. Evidence records now name each claim's real basis where it differs from the
    matrix row's (`tools/recount/sourced.py`, the citations beside the values).
  - `repo_root_token`, an opt-in schema key (a config-line string) for the vendor's own
    project-directory token inside a hook command, populated only where a primary source
    documents one: `claude_code`'s `${CLAUDE_PROJECT_DIR}` (code.claude.com/docs/en/hooks,
    read 2026-09-01). The field travels with its own evidence record, a pairing pinned by
    test because the stdlib validator has no `dependentRequired`.
  - The third gap is recorded as design feedback upstream, not as data: chock's witnessed
    Copilot-native hooks file (camelCase `preToolUse`, a `{"version": 1}` envelope,
    `bash`/`powershell`/`timeoutSec` entry keys) is a second, vendor-documented config
    surface beside the VS Code shape this adapter emits and D1 froze (no envelope,
    PascalCase, `command`/`windows`/`timeout`). `hook_entry` describes only the emitted
    shape, so the native surface has no honest home in the schema without new constructs.

### Changed
- **The stranded per-vendor evidence prose and the bundle templates are data now**
  (owner standard 2026-09-02: externalize, don't hardcode). No behaviour or wire change:
  every golden fixture is byte-identical and `bundle()` produces identical bytes for all
  12 agents.
  - The bare-ALLOW audit (`allow_semantics.py`), the packaging limits/also-reads/
    unrecorded tables (`packaging_limits.py`), the per-vendor content-rule reasons
    (`permissions_render.py`), and the bundler's two vouch-evidence strings moved into
    `data/allow-semantics.json`, `data/packaging-limits.json` and
    `data/permissions-content-reasons.json`, each note keeping its stated basis/date as
    structured fields and each table validated against a schema file beside it
    (`tests/test_data_tables.py`, same stdlib validator as the vendor entries). The
    Python modules are loaders with unchanged public names.
  - The bundle header, runtime and vendor-binding source moved to
    `data/templates/*.py.tmpl` with `__TOKEN__` placeholders swapped by `str.replace`,
    so each template is valid Python as-is and `ruff check` lints it (ruff
    `extend-include`, with a documented `F821` per-file-ignore for spliced names; the
    formatter excludes templates because their text is frozen into generated bundles).
    `tests/test_bundler_templates.py` pins token coverage both ways -- every token a
    template carries is supplied, none is orphaned, and no rendered bundle keeps one --
    and the package-data derivation test now walks `data/` recursively so the new
    template directory ships in the wheel.
- **Adopted the Sonar/Checkstyle/FindBugs-class ruff rule families** (owner standard,
  `plan/coding-standards.md` §3) across `src/`: complexity, naming, boolean-trap,
  exception-hygiene, dead-code and CLI-print-discipline checks, fixed category by
  category in bisectable commits, plus a new literal-duplication guard
  (`tools/literal_duplication.py`). Pure refactor -- no behaviour change; golden fixture
  replay, bundle equivalence and the 12-agent subprocess replay all pass unchanged.
  `tests/`, `tools/`, `examples/` and the two `docs/` asset scripts are marked
  `TODO(lint-adoption)` per-file-ignores, out of scope for this pass.

## [0.2.0] - 2026-09-01

### Added
- **The vendor config schema and all 12 entries** (`docs/design/dialect-families.md` D2):
  `src/agentseam/data/vendors/schema.json` and one `data/vendors/<agent>.json` per adapted
  agent, unused by the runtime yet (D3+ wires an engine onto this data). Every entry is
  produced by `tools/recount_vendor_config.py`, which derives each field by executing or
  AST-reading the current adapter and its D1 golden fixture rather than by hand -- module
  constants read directly, `parse()`'s field-fallback chains AST-walked, and every gate's
  grammar/`honours_escalate`/`honours_transform` replayed straight out of the frozen (payload ->
  stdout) wire truth. Family assignment and the marker-based `claims` table are the design's
  own stated judgment calls, recorded as small tables and pinned by
  `tests/test_vendor_config_claims.py`, which mutates a real claimed payload per declared
  marker and replays `claims()`. Per-claim evidence (owner decision 2026-09-01,
  `plan/agentseam-project.md` in org-plan) gives every claim group a `basis` (from
  `matrix_terms.BASES`), `date`, and the test that exercises it; schema validation fails a
  claim with none. `tools/validate_vendor_config.py` is a small stdlib-only JSON Schema
  subset validator (no third-party dependency) run as a test, not a runtime cost.
  `tests/test_vendor_config.py` adds the §3.3 consistency tests (config gates are a subset
  of the matrix's block-capable events; `config_path` agrees with the matrix) and answers
  both [h] hypotheses the design carried into D2: the `reject_probes` device stays at one
  named predicate (`looks_like_claude_code`, used by two vendors) against the ~3-probe
  budget, and PR #89's tuple-restoring loader is order-safe for `fields`' order-sensitive
  chains (demonstrated, not merely asserted).

### Changed
- **The bundler composes engine + entry for every config-driven vendor, trimmed to what
  the entry uses; the legacy adapter-splice path is deleted**
  (`docs/design/dialect-families.md` D6). `bundle()` now has exactly two compositions:
  `bundle_entry(cfg)` (public, so a thirteenth vendor's entry bundles without being
  registered) renders contract + one family-engine section + the inlined `VENDOR` literal +
  the runtime, and a dedicated dialect composition for `vscode_copilot` whose output is
  byte-identical to the legacy splice it replaces. The engine section is trimmed by
  composition, never by editing engine code: the family's bound entry points plus their
  transitive dependencies are extracted from the shared modules, minus the grammar
  renderers no gate of the entry speaks, the TOML emitter unless `config_format` is
  `toml`, and the probe/windows helpers the entry does not cite. Bundle sizes at the
  same base: cursor 883→608, windsurf 814→581, antigravity 796→643, F1 members −11–15%,
  F2 members −14% (`docs/design/dialect-families.md` §7 has the full table). The golden
  wire fixtures pass **byte-for-byte unchanged**, and the 12-agent bundler subprocess
  replay passes identically before and after the trim. New tests: every bundle replays
  the whole golden set (payloads x outcomes, plus both `hook_config` paths) through its
  own `main()`; every config-driven bundle carries exactly one family-engine section and
  exactly one `VENDOR` literal; grammar-renderer/TOML/probe presence is derived from the
  entry; and the §5.4 thirteenth-vendor test adds a synthetic vendor by config alone —
  schema-validated, bound, wired and bundled with no code. The dead
  `adapters/_common.py` helper (last user deleted in D3–D5) is removed, and the
  README/AGENTS.md/CONTRIBUTING "adding an agent" paths now describe the config entry
  rather than a hand-written module.
- **The three singleton adapters are folded onto the engine**
  (`docs/design/dialect-families.md` D5). `cursor`, `windsurf` and `antigravity` are no
  longer hand-written modules: each is a small family module (shape-inferred claims and
  event naming, which §3.3 keeps as code, plus cursor's G4 permission-object renderer and
  windsurf's G5 exit-code renderer) over the shared accessor and its
  `data/vendors/<agent>.json` entry, which now carries the dialect's words and note strings
  verbatim. The golden wire fixtures pass **byte-for-byte unchanged**. The engine devices
  this needed are opt-in schema keys absent from every F1/F2 entry: a generic dotted-path
  field accessor (`toolCall.args.X`, `workspacePaths[0]`, top-level `edits[].new_string`),
  `stringify`, `empty_object_events`, per-gate `words_at` overrides, `flag_note` templates,
  `hook_entry.also_wires` (windsurf's second pre_tool wire name, moved out of
  `entry_extra`, which would have copied it into entries verbatim), the `cursor` and
  `flat_entries` hook wrappers with `group` nesting, and a G1 block reroute for an escalate
  degraded from a transform where the entry names that degradation. `_hook_json.py` split
  by activity into `_payload.py` (claims/parse) and the renderers to stay in the review
  budget. windsurf's `pre_mcp_tool_use` gate — blocking in the adapter but invisible to
  D1's one-wire-per-canonical-event fixture — joins `_EXTRA_GATE_NAMES` and is recounted by
  executing the dispatcher. vscode_copilot remains the one dialect module (W38's recorded
  design feedback; folding it is an owner decision).
- **The four `flat_decision` adapters are folded onto the same engine**
  (`docs/design/dialect-families.md` D4). `gemini_cli`, `tabnine`, `junie` and `grok` are
  no longer hand-written modules: the D3 engine executes their `data/vendors/<agent>.json`
  entries, which now carry the G1 renderer data (verdict `words`, `degrade_notes` verbatim
  from the deleted adapters, `reason_defaults`). The golden wire fixtures pass
  **byte-for-byte unchanged**. The devices F2 needed are all word/grammar-table
  extensions, each an opt-in schema field: an escalate word path in the G1 renderer, the
  `hook_specific_tool_input` (gemini) and `top_level_updated_input` (junie) transform
  bodies, template degrade notes filling (reason, wire event) slots (gemini's
  ask-degradation), per-gate reason defaults and allow-silence and allow-body context
  (junie's Stop/`additionalContext`), a reverse-map fallback for payloads carrying no wire
  event name (tabnine's hand-built events), a `tool_input` envelope chain (grok's
  `toolInput`), write-gated content (gemini), and literal hook-entry extras (tabnine's
  `name`). junie's `PermissionRequest` alias gate is recounted explicitly via
  `_EXTRA_GATE_NAMES`, same as devin's. `bundle()` now composes engine + inlined `VENDOR`
  literal for these four too (measured: gemini_cli 690, tabnine 664, junie 664, grok 664
  lines, from 458/409/429/439 — real numbers in the design doc §7). Two respond()-direct
  behaviours the events table cannot express did not survive the fold: tabnine no longer
  answers the undocumented `BeforeModel`/`AfterModel` wire names (they map to no canonical
  event, and the dispatcher never reached them), and gemini_cli no longer honours a
  rewrite at gates whose recounted capability is deny-only — both unreachable through
  `handle()`, so the wire through the dispatcher is unchanged.
  `test_the_unverified_vocabulary_is_still_only_tabnine` is retired exactly as §5's table
  prescribed; its intent lives on as
  `test_vendor_config.py::test_vocabulary_basis_is_unverified_only_for_tabnine`, a config
  derivation instead of a source grep.
- **Four `hook_json` adapters are now one engine plus their vendor config entries**
  (`docs/design/dialect-families.md` D3). `claude_code`, `codex_cli`, `kimi_code` and
  `devin` are no longer hand-written modules: `adapters/_hook_json.py` (marker claims,
  ordered field-fallback parse, G1/G2 verdict renderers and the shared
  `hookSpecificOutput` context/transform bodies) and `adapters/_hook_entry.py` (hook-config
  wrappers, kimi's TOML emitter) execute each vendor's `data/vendors/<agent>.json` entry,
  bound behind the unchanged `adapters.get()` surface by `adapters/_family.py`. The golden
  wire fixtures pass **byte-for-byte unchanged** — the D1 freeze was the acceptance gate
  for the whole fold. To carry the dialect as data, the schema gains the §3.1 renderer
  fields D2 deferred (verdict `words`, `degrade_notes` verbatim from the deleted adapters,
  `reason_defaults`, `note_style`, `echo`, context-event lists) plus three claims fields
  that replace notes-only caveats with checked data (`accept_names`, `accept_when_all`,
  `reject_markers_unless_probe`), each with schema mutation tests and behavioural replay
  tests. devin's `PermissionRequest` gate is now recounted explicitly (the W37
  `_EXTRA_GATE_NAMES` generalization). `bundle()` composes engine + an inlined `VENDOR`
  literal for config-driven agents (measured: claude_code 650, codex_cli 636, kimi_code
  624, devin 650 lines, from 494/452/458/451 — the §4 growth-for-generality trade, real
  numbers now in the design doc) and still splices the other eight adapters legacy-style.
  `vscode_copilot` deliberately stays a dialect module: its three-path `claims()` and
  memory-tool parse branch are payload-content branching the config/code line (§3.1)
  keeps as code — recorded as an answered [h] in the design doc. `looks_like_claude_code`
  moved to `adapters/_probes.py`, shared by the engine and `gemini_cli`.
  (`plan/acs-alignment-and-delegation.md` §1 in the org-plan repo). `ASK` is renamed to
  `ESCALATE` and `REWRITE` to `TRANSFORM`; `ASK`/`REWRITE` and `Decision.ask()`/
  `Decision.rewrite()` remain as aliases bound to the same strings, so every existing
  `is`/`==` comparison against the old constants, and every `Decision("ask", …)` /
  `Decision("rewrite", …)` call, keeps working unchanged (`Decision.ask()`/`.rewrite()` now
  emit a `DeprecationWarning`). Added `WARN` (ACS `warn`): permits the action with no change
  and records a warning; `allow_semantics.WARN_SPEAKS` starts **empty** -- no adapter's
  warning channel is established yet, so `dispatch.degrade()` reduces every `warn` to a
  plain, honestly-labelled `allow` (`degraded_from` recorded), the same shape `vouch` already
  gets on ten of twelve adapted agents. `vouch` itself is unchanged: ACS's verdict set is
  closed and cannot express it, so it keeps degrading to `allow` exactly as before -- ACS is
  simply the thirteenth surface on which that happens. `pre_model_call`/`post_model_call` are
  **not** adopted (no adapted agent exposes either hook yet; adding them now would be 16
  matrix rows every one of which grades `none`).
  `matrix.capability()` now returns both a `"rewrite"` and a `"transform"` key (same value)
  for one minor version; `can_transform()` joins `can_rewrite()`. `degraded_from` now reports
  the canonical ACS spelling (`"transform"` in place of `"rewrite"`) -- a real break, called
  out here because it is a value inside `evidence`, not a name, so no alias can cover it. Both
  `VOUCH` and `WARN` are now exported from the package top level, fixing the pre-existing
  asymmetry where `VOUCH` was reachable only via `agentseam.contract.VOUCH`. No change to any
  vendor wire format: adapters still speak `ask`/`rewrite`/etc. as the vendor's own words,
  untouched, and W34's golden fixture replay suite passes unchanged as the proof.
- **Bundle output bytes differ from 0.1.1.** The repo-wide comment strip and docstring
  collapse ([#88](https://github.com/open-coder-ai/agentseam/pull/88)) touched every source
  `bundler.bundle()` composes, including `bundler.py` itself, so a same-version rebuild no
  longer produces identical bytes to a 0.1.1 bundle. No API, behaviour, or capability claim
  changed. Consumers that pin the bundle by hash must regenerate and re-pin.

### Fixed
- **`tools/capture.py` wrote the recording probe world-readable-and-executable
  (`0o755`).** The probe is written and then run by the same user's own agent tooling, so
  owner-only access (`0o700`) is sufficient — the only `security-extended` CodeQL finding on
  main.
- **`gemini_cli` and `tabnine` hand-wrote `REVERSE_EVENT_MAP`.** Both are exact inverses of
  their `EVENT_MAP`, like `claude_code`'s already-derived map; a hand-maintained copy could
  drift from the map it mirrors with no check to catch it. Both now derive it the same way.
- **`pyproject.toml`'s `version` was unchecked against `agentseam.__version__`.** Only
  `CITATION.cff` was verified to track the package; a wheel could ship with the two
  disagreeing. `test_repo_standards.py` now checks both.
- **`matrix.json`'s `kimi_code` row named the wrong config file (`config.toml`, missing
  the `~/.kimi-code/` directory `kimi_code.py`'s own `CONFIG_PATH` has always used).** Found
  while implementing D2's `config_path` agrees with the matrix consistency test.
  `data/vendors/*.json` was not shipped as package data; `pyproject.toml`'s
  `package-data` now also matches `data/vendors/*.json`.

### Internal
- `claude_code`, `gemini_cli`, `grok`, and `junie` shared an identical `hook_config` body;
  it now lives once in `adapters/_common.py` and the four adapters bind it to their own
  `REVERSE_EVENT_MAP`. `bundler.py`'s existing cross-module composition (already used for
  `_windows.py`) carries it into each affected bundle unchanged.

## [0.1.1] - 2026-08-30

### Fixed
- **`bundler.bundle()` emitted one module-level import per composed source.** Composing N
  sources that each legitimately `import json` produced N module-level imports of the same
  module in the bundle. Harmless at runtime, and every static analyser in every consumer's
  repository reported it against *them*: it surfaced as 7 CodeQL alerts on chock's vendored
  runners ([open-coder-ai/chock#73](https://github.com/open-coder-ai/chock/pull/73)), where a
  generated file cannot be hand-fixed because it is byte-pinned. Module-level absolute
  imports are now hoisted into one deduplicated preamble, counted by *module* rather than by
  bound name — `import json` and `import json as _json` are two bindings of one module, which
  is exactly the case that slipped through. Extra names become plain assignments rather than a
  second import.

  Imports **inside a function body are deliberately left alone**: those are the source
  module's own decision about when to pay for an import, and rewriting a function body is
  more than a source-composer should do. Bundles remain deterministic and byte-stable for
  identical inputs, and still exec standalone with no agentseam present.

### Changed
- **Bundle output bytes differ from 0.1.0.** No API, behaviour or capability claim changed —
  only the import preamble. Consumers that pin the bundle by hash (chock's
  `VENDORED_RUNTIMES`) must regenerate and re-pin. `GOVERNANCE.md` now states plainly that
  bundle bytes were never part of the semver contract, which it had been silent on.

### Documentation
- **`vouch` was missing everywhere a reader would look for it.** The decision type has five
  outcomes; `README.md`, `llms.txt` and the generated per-vendor example pages all described
  four. The examples now drive `Decision.vouch()` through every adapter, which is where it
  matters most: on all but the two vendors in `allow_semantics.VOUCH_SPEAKS` it reduces to a
  plain `allow`, and each page now shows which side of that line its agent is on.
- **The social preview card said `DECISIONS · 4`.** Its generator claimed to derive the
  vocabulary but filtered a tuple typed into the file, so it could only ever find names
  already listed there and `rewrite` was invisible to it. It now reads the constructors off
  `Decision`, cross-checked against the module-level outcome constants. A derivation that
  cannot discover a name nobody told it about is not a derivation.
- **`CITATION.cff` still said 0.1.0** after the bump in this same release, and
  `examples/generate.py` could silently omit an outcome. Both are now asserted in CI
  (`tests/test_repo_standards.py`, and an assertion in the generator itself) rather than
  left to inspection.
- **The brand generator wrote its output relative to the working directory.** The check job
  runs from `docs/assets/` while the README says to run it from the repository root, so the
  documented invocation wrote a second copy of the card where nothing read it and left the
  committed one stale. Paths are now anchored to the script.

## [0.1.0] - 2026-08-30

### Added
- **The `EXECUTABLE` packaging part.** Packaging modeled the hook *config* (`HOOKS`) but had
  no part for the executable file a hook command runs, so a consumer shipping a guard script
  had to place it itself and hand-build the path. `Part` gained an `executable` flag; `Plan`
  gained `executables`, the rendered paths needing the bit set. `claude_code`, `gemini_cli`
  and `vscode_copilot` record a `scripts/` location (Claude Code's own documented example;
  Gemini CLI and VS Code follow by the same location-discovery convention, with no vendor
  restriction against it). `codex_cli` and `cursor` degrade honestly to the documented
  `PART_LIMITS` refusal: neither vendor's manifest or docs name a place for one. New
  `packaging.executable_ref(agent, path)` composes the `plugin_root`-relative reference a
  hook command should use, or returns the bare path for a repo-local format that never
  relocates at install -- never a guessed token. `gemini_cli`'s `plugin_root`, previously
  unestablished, is now `${extensionPath}`, sourced directly from the vendor's own
  `docs/extensions/reference.md`.
- **The Copilot Agent Plugins 1.0 marketplace bundle.** A distinct artifact from
  `vscode_copilot`'s repo-local hooks: `plugin.json` (with a required, fixed `$schema` field
  -- omitting it silently falls back to an unrelated legacy format) plus
  `com.github.copilot/hooks/hooks.json`, sourced from `microsoft/vscode-docs`'
  `docs/agent-customization/agent-plugins.md`. Skills and `mcp.json` are the standard's own
  portable component types, found by location exactly like every other plugin format here.
  The honesty gate: VS Code's own docs state plugin hooks "fire in addition to any other
  hooks configured for the same event," and separately that Copilot CLI and the Copilot app
  read the same namespace; Copilot CLI's own `hooks-reference.md` independently lists
  "hooks contributed by installed plugins" in its combined, executed loading order --
  recorded as docs-basis, not live-verified, with an open, unconfirmed bug report
  (`github/copilot-cli#2540`) noted rather than omitted. No separate adapter is registered:
  `vscode_copilot`'s adapter already claims this exact wire dialect, and a second one with an
  identical `claims()` would make every VS Code/Copilot CLI payload ambiguous to
  `adapters.detect()`. The matrix row (`TIER_UNADAPTED`, `events={}`) claims nothing dispatch
  cannot actually deliver under this identity; the real, cited evidence lives in its
  `notes`/`verified` fields.
- **`hookSpecificOutput.additionalContext` on the Claude Code adapter.** `Decision` gained a
  `context` field (every constructor, default `None`): free text meant for the model,
  independent of outcome, on the vendor surfaces that take side-channel context injection.
  Wired at `SessionStart` and `UserPromptSubmit` per Claude Code's own docs -- explicitly
  nested, top level is silently ignored -- docs-basis, not run against the live 2.1.247
  session that settled the rest of this adapter's response contract. An adapter with no such
  surface drops it silently, the same honest-degrade shape as an unsupported outcome.
- **The `vouch` decision outcome (owner decision D6).** `ALLOW` means "no objection"; `VOUCH`
  means "I actively approve -- skip the user's own confirmation," the exact word a bare
  `ALLOW` was previously found speaking by accident on some vendors (`allow_semantics.py`'s
  whole reason for existing). New `Decision.vouch(reason, evidence, context)`. Which vendors
  may actually speak that word is `allow_semantics.VOUCH_SPEAKS`, an explicit, evidenced
  allowlist -- deliberately **not** every vendor silent-by-default on a bare allow: `codex_cli`
  is silent by the same default, but its own evidence says the explicit word is **rejected
  outright** (a hook error, which fails open), the opposite of what `vouch` means. Only
  `claude_code` and `vscode_copilot` have real evidence (of differing strength) that the word
  means what `vouch` means. `dispatch.degrade()` reduces `vouch` to a plain, honestly-labelled
  allow (`degraded_from` recorded) for every other agent, in one place rather than per-adapter.
  Must land before the API freezes at this release.

### Known limitations at this release
- **R3 — Cursor's ask dialect is not yet event-selectable.** Cursor honours `ask` only at
  `beforeShellExecution`/`beforeMCPExecution`, not at the generic `preToolUse` a deny-style
  policy needs. If a consumer ever ships an ask-style Cursor policy, `install()`'s one-to-one
  `REVERSE_EVENT_MAP` cannot express it. No code change until that consumer exists --
  tracked in [#73](https://github.com/open-coder-ai/agentseam/issues/73) so the resolution
  isn't silently re-litigated.
- **R2's Copilot marketplace-bundle hooks are docs-basis, not live-verified** (see above);
  the open `github/copilot-cli#2540` report has not been reproduced or resolved here.
- **`claude_code`'s membership in `allow_semantics.VOUCH_SPEAKS` rests on a documented
  sibling-product analogy**, not a claude_code-specific live capture the way
  `vscode_copilot`'s does. A future live session could settle it more strongly in either
  direction.

### Added
- **The three per-vendor lookups a policy engine needs and could get nowhere else.** All
  three share a failure shape: get them wrong and nothing raises -- the hook command resolves
  to a path that is not there, or the matcher matches nothing -- while the install still
  reports success and the guard never fires.
  - `packaging.plugin_root(agent)`: the token a hook command uses to reach its own plugin
    directory. Four spellings across three products, source-verified: Codex's `discovery.rs`
    sets `PLUGIN_ROOT` **and** `CLAUDE_PLUGIN_ROOT` ("for OOTB compat with existing plugins
    that use this env var"), and VS Code lists both as `pluginRootTokens`. **`${CODEX_PLUGIN_ROOT}`
    is recorded as a trap**: it appears in Codex's own TUI hook browser as sample text and is
    set nowhere in the tree, so a command copied from there resolves to nothing.
  - `adapters.shell_tools(agent)`: the tool name a shell command arrives under. Recorded only
    where established -- `Bash` for Claude Code, `run_shell_command` for Gemini CLI -- and `()`
    everywhere else, which means "not established", not "no shell tool".

### Changed
- **The Cursor adapter no longer writes a `matcher` it cannot vouch for.** Cursor's matcher
  does not mean the same thing at every event: under `beforeShellExecution` it is a regex over
  the COMMAND TEXT, not a tool name, so the `"Bash"` a caller would reasonably pass matches
  almost nothing and quietly disables the gate. What `preToolUse`'s matcher matches was not
  established here, and an unverified matcher is the same silent failure with less warning. No
  matcher gates every call, which over-gates rather than under-gates -- the safe direction, and
  the conclusion a sibling guardrail reached independently after shipping this format. Adapters
  whose matcher IS established still write one; this is about Cursor, not a retreat from
  matchers.

### Added
- **Codex CLI and Cursor packaging, closing the last gap between agentseam and the sibling
  guardrail it is meant to absorb.** Both were `UNRECORDED` with an honest reason ("the
  directory layout was not established here"); both are now recorded. Codex is read from the
  vendor's own source (`core-plugins/src/manifest.rs`, `loader.rs`); Cursor is closed source,
  so its row rests on vendor docs plus the layout a shipped sibling implementation emits, and
  the row says so rather than implying equal footing.
- **A manifest can now DECLARE its component paths, which two of the four formats require.**
  Claude Code and Gemini CLI find components by location; Codex and Cursor resolve them from
  the manifest, and Codex validates the `./...` syntax of each. A manifest carrying only name
  and version would have shipped a plugin whose skills and hooks are never loaded, with
  nothing reporting an error. Only the parts a bundle actually has are declared -- pointing at
  `./skills` in a bundle with no skills advertises a directory that is not there.
- Recorded for Codex: of its two manifest formats **only Legacy carries hooks**. An Agent
  Plugins 1.0 manifest has its hooks discarded at load time (`if loaded_manifest.format ==
  PluginManifestFormat::AgentPlugin { (Vec::new(), Vec::new()) }`), so shipping the Copilot
  package to Codex installs a guard whose enforcement is deleted while its description still
  claims it.

### Fixed
- **Aider was claimed to read `AGENTS.md` natively, and does not.** `INSTRUCTION_FILES` marked
  it `shared: True`, which is precisely the "wrong True" the comment above that table warns
  about: `plan()` counted aider as covered, wrote only the shared file, and aider read none of
  it. Aider discovers nothing by convention -- it reads what `.aider.conf.yml` lists under
  `read:`, which is why a sibling guardrail ships that conf file next to its CONVENTIONS.md.
  Corrected to `False`, the conservative direction the module mandates. The arithmetic moves
  from "15 agents, 8 files" to "15 agents, 9 files" in the README and its pinning test.
  Writing the conf file itself is not yet expressible here (`imports` renders a note, not a
  second file) and is left as a stated gap rather than a silent one.

### Fixed
- **`tool_input` is not always an object, and the string form blinded every guard.** Live
  capture on VS Code Copilot (2026-08-29), the first real payloads this adapter has ever
  had: the same `Edit` tool sent `tool_input` as an **object** in one run and as a
  **129-character JSON string** in another, the two runs routed to different models. Against
  the object the parser reported the file and its content; against the string it reported
  neither, so a policy denying on secret content saw an empty write and allowed it. The
  `isinstance` guard added when `parse()` was made total stopped the crash -- and a crash is
  an allow -- but resolved the string to `{}`, which is the same blindness without the
  traceback. `contract.tool_input_of` now decodes it, and every adapter reads through it.
  Pinned by an invariant stated as an equivalence -- the string form must parse to what the
  object form parses to -- so an adapter whose vendor does not use `tool_input` is not
  accused of a bug, and only reading one shape and not the other is forbidden.

### Changed
- **VS Code Copilot's row moves from `vendor-source` to `live-partial`.** The capture
  corrected the write-tool vocabulary the adapter had explicitly deferred to a live round:
  the tools are `Edit`, `Read` and `Glob`, sending `path`/`old_str`/`new_str` -- not the
  `create_file`/`edit_file`/`apply_patch` a filed finding had assumed. Those keys were
  already in the generic parse chain, so the guessed *names* never mattered; the wire
  *shape* did. Five events observed; `initial_prompt` (SessionStart) and `stop_reason`
  (Stop) appear in no vendor doc read here.
- **The redactor lost structure inside JSON-encoded strings.** It recorded the `Edit`
  payload as `<str:129>`, which reads like an id, so a capture run specifically to learn
  which keys the write tool carries came back saying nothing. A string that parses to a dict
  or list is now unwrapped and redacted as the structure it is, marked `<json-string>` so a
  reader can tell the vendor sent a string. Nothing is loosened: a test puts a secret inside
  an embedded field and asserts it does not survive.

### Changed
- **Cursor's "silence blocks" question is settled live, and the answer is a mechanism, not a
  rule.** Two trials on Cursor 3.17.8 (Windows, 2026-08-28) of one `beforeShellExecution`
  hook that read stdin, logged, and exited 0 in silence, against `echo hello`, differing in
  a single key: **without `failClosed` the command ran; with `failClosed: true` it was
  blocked.** So an empty response at a Cursor gate is neither a refusal nor an abstention --
  it is a hook *error*. Fail-open ignores it; fail-closed refuses on it. Both readings #65
  recorded collapse to the second, and the #23 note's flat "an empty response is not an
  allow" is retired: that rejection was real, but the hook carried `failClosed: true`, which
  `hook_config()` set on every gate with no way to opt out. `cursor` stays `ALLOW_REQUIRED`
  -- now proven, and for the opposite reason to the one predicted: because these gates
  install fail-closed by *default*, a silent adapter would refuse every allowed tool call.
- **Two facts the same run recorded that nothing here had.** `beforeShellExecution` fires
  **twice for one command** (`sandbox: true`, then `sandbox: false` on Cursor's own retry),
  so a policy with side effects double-counts and a deny must hold on both passes. And the
  row's open non-observation -- three capture sessions in which that event never fired -- is
  resolved as *our own wiring*: `REVERSE_EVENT_MAP` sends `pre_tool` to `preToolUse`, so it
  was never installed. Wired, it fires. The row's basis is extended from a payload capture
  to a response-contract experiment.

### Added
- **Sixth invariant: a gate installed fail-closed is never answered with silence.** The
  experiment above makes a specific defect cheap to commit -- move one Cursor gate to a
  silent allow, the direction four other adapters were deliberately moved in #62 and #64,
  and every allowed tool call is blocked on the vendor's strongest posture, with no error a
  user would attribute to the guardrail. Written against the `fail_closed` capability rather
  than against Cursor, so an adapter that gains it is covered on arrival. Verified by
  reintroducing the bug it targets. Suite 1004 -> 1006.

### Fixed
- **The Cursor "silence blocks" note recorded the wrong cause.** A `beforeShellExecution`
  hook that produced no stdout was witnessed rejecting a real command, and that observation
  stands -- but the hook carried `failClosed: true`, which `hook_config()` set on every
  permission gate at the time with no way to opt out (`fail_closed` arrived later, in #60).
  Cursor's documented default is fail-*open*, so "an empty response is not an allow" was
  only one of two readings; the other is that an empty response is a hook *error*, refused
  only because that gate had been asked to fail closed. A sibling guardrail installs the
  same event without `failClosed` and does not block the commands it allows, which favours
  the second. `cursor` stays `required` -- agentseam installs these gates fail-closed by
  default, so silence is not safe under its own installs either way -- but the note and the
  `allow_semantics` row now carry both readings and the one-line live test that separates
  them. If it comes back the second way, Cursor moves to `silent` and joins the rest.

### Changed
- **A bare `ALLOW` now means the vendor's default, and every adapter records which spelling
  that is.** `ALLOW` says one thing -- "this handler has no objection" -- and adapters were
  spelling it two ways, six silent and six speaking an explicit approval, with nothing
  recording which was deliberate. That split was not cosmetic: on VS Code Copilot and Claude
  Code the explicit word is read as *skip the user's confirmation*, so a policy that simply
  did not match was disabling the user's own protection on every tool call. Those two were
  fixed; `agentseam.allow_semantics` is the audit of the other ten, with the evidence per
  vendor, and a fifth CI invariant holds the code to it. The rule is not "always be silent":
  on Cursor an empty response was witnessed to REJECT the call, so abstaining there would
  block the user's work -- four kinds, not a boolean. Three rows (antigravity, devin,
  tabnine) rest on documentation that answers neither half and are recorded `unverified`
  rather than moved on a guess; the set is pinned by a test so adding to it cannot be quiet.

### Fixed
- **Gemini CLI honours `ask`, and this library was answering it with `deny`.** The vendor's
  hooks reference gives the vocabulary as allow/deny, so the adapter degraded every `ask`
  into a block "because no interactive confirmation exists in this protocol". Its source
  says otherwise: `isAskDecision()` becomes `PolicyDecision.ASK_USER`, which calls
  `resolveConfirmation` with `forcedDecision: 'ask_user'` -- a prompt that fires even where
  the user's own policy rule would have auto-allowed the call, which is a *stronger* ask
  than most vendors here can express. A guardrail that meant "let the human choose" was
  telling the agent it was blocked, and the human never saw the choice. Honoured at
  `BeforeTool`; still degraded at `BeforeAgent`/`AfterAgent`, where only
  `isBlockingDecision()` is consulted and an `ask` would be a word nothing reads. The row's
  evidence basis moves from `vendor-docs` to `vendor-source`, and the same reading
  established that Gemini reads `allow` nowhere at all.
- **No agent is rated `enforced` any more.** VS Code Copilot's `pre_tool` was the only row
  claiming `FAIL_CLOSED`, the strongest word in the vocabulary, and the vendor's own source
  contradicts it: `hookExecutor` treats exit 2 as a blocking error and *any other* non-zero
  exit as a `NonBlockingError`, which becomes a warning the tool call proceeds past. A
  guard that crashes, times out or is missing does not block. The row is `FAIL_OPEN`, its
  `ask` and `updatedInput` claims are unchanged (both are native and honoured in
  `languageModelToolsService`), and `post_tool`, `prompt_submit`, `stop` and
  `subagent_stop` gain the block they can really do. A test pins the absence so restoring
  `FAIL_CLOSED` anywhere has to come with the observation justifying it.
- VS Code Copilot's evidence record now cites the files it was actually read from
  (`hookTypes.ts`, `hookSchema.ts`, `hookCompatibility.ts`, `hookCommandTypes.ts`,
  `chatHookService.ts`, `hookResultProcessor.ts`, `languageModelToolsService.ts`) instead
  of two names, and is dated to that reading.
- Codex CLI's evidence record now says `live-run-partial` rather than `vendor-source`: two
  live sessions (Codex CLI 0.150.1, Windows, 74 payloads) claimed by this adapter, with
  `observed` naming the five canonical events actually seen fire and the row's other four
  still resting on source. The old record also cited
  `app-server-protocol/.../HookEventName.ts`, which is dropped and called out by name --
  that file is a ts-rs binding for the App Server's IDE-facing protocol, not the CLI hook
  dialect this adapter speaks, and citing it is precisely what put camelCase event names in
  this adapter for as long as it existed.

### Added
- **Every adapter now declares the decision words its vendor accepts**, and a test asserts
  `respond()` emits nothing outside that set. Each `DECISION_VOCABULARY` is cited to where
  the value is recorded — the vendor's source, its documentation, or the adapter's own
  docstring.

  This is the guardrail for a defect class found twice by hand in one week: `junie` emitted
  `"deny"` where the vocabulary is allow/ask/block, at all three of its permission gates.
  Most of these agents fail **open**, so an unrecognised decision is not a louder refusal —
  it is a *permitted action*, reported to the caller as a block. The rest of the suite could
  not see it, because it asserted the *shape* of a response and never asked whether the
  vendor had a word for it.

  Verified by reintroducing the Junie bug: the test fails with the exact word and event.

  **What it does not catch**, stated plainly: `claude_code`'s defect used a *valid* word in
  the *wrong envelope* (`permissionDecision` at events reading a top-level `decision`).
  Word-checking cannot see placement — reintroducing that bug leaves this test green. That
  class still needs a live contract experiment (`tools/probe_contract.py`).

  One vocabulary is marked `UNVERIFIED` — `tabnine`'s, which rests on nothing recorded
  anywhere in this repository. It is deliberately left as-is rather than guessed at, with a
  test pinning that it stays the only one, so the exception cannot quietly spread.

- **A second invariant: `respond()` may only speak a verdict where the matrix says one is
  read.** A decision word at a detect-only event is a refusal nobody reads — and worse than
  useless, because it is indistinguishable on the wire from a real gate verdict and invites
  a log or a downstream consumer to record a block that never happened.

  Writing it immediately found two more, both open "certain" items in the vendor-truth
  backlog and neither previously caught by any test: `devin` returned `{"decision":
  "block"}` at `post_tool`, `session_start` and `session_end`, and `gemini_cli` returned
  `{"decision": "deny"}` at `pre_compact`, `session_start` and `session_end` — each
  contradicting its own matrix row. Both now stay silent there; `devin` keeps recording the
  finding as `additionalContext` at the events that have that channel. Verified by
  reintroducing the `devin` case, which the test rejects by event and word.

### Fixed
- **A guardrail with no objection was disabling the user's own permission prompts.** On
  `claude_code` and `vscode_copilot`, a bare `Decision.allow()` at `pre_tool` emitted
  `hookSpecificOutput.permissionDecision: "allow"`. That is not the same statement as "the
  handler has no objection", and the difference is the user's confirmation dialog.

  For VS Code this is **proven from the vendor's source**, not inferred:
  `languageModelToolsService` returns `autoConfirmed: { ConfirmationNotNeeded, "Allowed by
  hook" }` on exactly that value. For Claude Code the vendor documents what *silence* does,
  verbatim — *"Exit code 0 with no output means the hook has no decision to report, so the
  tool call continues through the normal permission flow"* — while saying nothing about an
  explicit allow. So one option has recorded, safe semantics and the other is a guess.

  A handler returns allow for everything its policy does not match, which on a normal
  session is every tool call. Installing agentseam therefore turned off the user's
  confirmation prompts for the whole session — the opposite of what a guardrail is for.

  A bare allow is now silence. `deny`, `ask` and `rewrite` are unchanged; **rewrite keeps
  the explicit allow**, because `updatedInput` is the only way to express a rewrite and
  approving the *substituted* call is what the handler asked for. `codex_cli` already
  behaved this way, for a different vendor reason.
- **Six adapters crashed on a malformed `tool_input`, and a crash is an allow.** `parse()`
  raised `AttributeError` whenever `tool_input` was a truthy non-dict (a string, a list, a
  number), and three raised on an `edits` list holding non-dicts. `dispatch.run` wraps only
  the JSON decode — everything after it runs unprotected — so the exception killed the hook
  with exit 1, which almost every vendor here treats as a non-blocking error. The call
  proceeds. The one failure this library exists to prevent, caused by the library.

  Five adapters already hardened with `isinstance`; the inconsistency is what kept it
  invisible. `tool_input` is whatever the agent chose to serialise, and its shape is not
  ours to assume.

### Added
- **A fourth invariant: `parse()` never raises.** Nine hostile payload shapes × every
  adapter, 108 cases. None exotic — a vendor adding a scalar-argument tool, or a serialiser
  that flattens, produces them.

- **`installed()` answered a substring question, not an ownership one.** It was
  `owner in json.dumps(config)`, a text search over the whole serialised file. Two ways that
  lied, both real and both present in this repo:
  - Antigravity's config group is literally named `agentseam`, the default owner. After
    `uninstall`, the leftover empty group kept the witness True **forever** — `installed()`
    reported a guard that was gone.
  - `agentseam-capture` *contains* `agentseam`, so asking whether the default owner had a
    guard installed answered True when only the capture probe was wired. This repo's own
    capture test asserted exactly that, which is how long a prefix collision can hide.

  It now looks for the ownership marker carrying that owner's value.
- `kimi_code`'s `hookSpecificOutput` now carries `hookEventName`. The recorded claim
  is that Kimi takes Claude Code's shape wholesale, and Claude Code's carries it; omitting a
  field from a shape we say we are copying is an unforced difference from the thing we claim
  to be.

### Changed
- `windsurf.respond()`'s docstring claimed the reason "goes to stderr because that is the
  only channel Windsurf reads". It does not — the dispatcher writes the response text to
  **stdout**, and nothing in this project establishes that Windsurf reads stderr. The matrix
  note already records the honest position: Windsurf has no machine-readable reason channel
  at all, so a blocked action arrives without an explanation. Corrected rather than papered
  over, because "there is nowhere to put the reason" is a real limitation worth stating.
- `devin`'s dead `SHELL_TOOL` constant is removed. Its comment claimed it was "named here so
  `Event.command` is populated the same way as elsewhere"; `parse()` never read it. A
  constant documenting behaviour the code does not have is worse than no constant, because
  the next reader believes it.

- **Installing a second owner permanently orphaned the first owner's hooks.**
  `_strip_owned` dropped the ownership marker from *every* dict regardless of owner, so
  `install(..., owner="b")` silently un-owned everything `"a"` had written — and afterwards
  **neither could be uninstalled**. Both sets of entries stayed in the user's real settings
  file with nothing left to identify them: permanent pollution, produced by the one
  operation whose entire purpose is to be reversible. Now only the caller's own marker is
  dropped; everyone else's survives.
- **The capture probe was wired as a fail-closed gate on Cursor.** The probe always allows,
  but `install` gave it the same config a real guardrail gets — including `failClosed: true`
  — so a probe that could not launch (moved repo, wrong interpreter) would **block the
  user's real command**. Verification that costs someone a broken session is not worth
  running. `install(..., fail_closed=False)` now marks an observer, and `capture.py` uses
  it. Real guards are unchanged: this stops a recorder pretending to be a gate, it does not
  weaken a gate.

  The flag reaches only adapters whose `hook_config` accepts it — today just `cursor`, the
  one vendor with a per-hook fail mode — forwarded by signature rather than by name, so an
  adapter that grows the knob later gets it without a change in `install`.

- **`kimi_code` claimed a gate at four events that cannot block.** `UserPromptQueued`,
  `PermissionRequest`, `StopFailure` and `Interrupt` mapped onto `prompt_submit`, `pre_tool`
  and `stop` — canonical events the matrix rates blocking — while being fire-and-forget per
  the vendor and absent from `BLOCKING_EVENTS`. So `can_block("kimi_code", "prompt_submit")`
  answered True, a handler denied a prompt-injection attempt at a `UserPromptQueued`
  payload, and `respond()` dropped it in silence: a gate that reported a block and permitted
  the act.

  They now resolve to `UNKNOWN`, which keeps what is true and drops what is not. `claims()`
  still identifies these payloads — the consumer is not blinded to the moment — and `parse()`
  simply refuses to relabel a fire-and-forget event as a gate, so no policy keyed to a
  canonical event fires on one.

  This removes the last exception from the silent-gate invariant. It shipped with these four
  pinned; rather than excusing them, the mislabelling is gone, so there is nothing left to
  excuse and no exception list survives.

- **The capture probe was unrunnable under PowerShell, on every agent.** `capture.py` wired
  `"C:\py.exe" "probe.py" agent` — correct for POSIX shells and `cmd.exe`, and chosen for
  interpreters under paths with spaces. PowerShell is the gap: a line *beginning* with a
  quoted path parses as a string expression, not an invocation, so nothing runs. Two vendors
  are now known to wrap hooks that way on Windows (Codex; VS Code Copilot via
  `hookExecutor.ts`'s `getShellCommand`), and both have per-platform override fields they now
  use — but the other ten record no such field, leaving the command string as the only lever.

  It is now unquoted whenever the interpreter path has no spaces, which parses in command
  mode in all three shells and needs no vendor support. A path *with* spaces keeps its
  quotes — there is no single string that works everywhere — and `install` warns when that
  combination meets an adapter with no override, rather than silently picking one shell.
  Safe here in a way it would not be in a real guard: the probe always allows, so an
  invocation that fails to resolve costs a capture, not a gate.

### Added
- `capture.py install --agent detected` wires every agent whose config location exists, so a
  capture evening records whichever agent actually gets opened instead of one guess. Wiring
  several at once also makes double-firing visible — that is how Cursor was found to load
  Claude Code's config as well as its own, with every event arriving twice.

- **A regression introduced and caught in the same change: `devin`'s `PermissionRequest`
  stopped blocking.** Scoping `respond()` to a blocking-events tuple (above) left out
  `PermissionRequest`, which maps to canonical `pre_tool` — so a deny at a permission gate
  began returning `""`, which is an allow. Found by re-reading the diff against `main`
  rather than by any test, which is not a net worth relying on.

  Hence a third invariant: **a deny at a blocking event is never silent.** It drives *every*
  vendor event name rather than the shipping payload corpus, because the corpus only
  exercises each canonical event's primary vendor name and the aliases are exactly where
  this hides. Verified by reintroducing the regression.

  It tests "said something", not "used a decision word" — `cursor` refuses at
  `beforeSubmitPrompt` with `{"continue": false}` and no decision word at all, which is a
  real block in that dialect; a word-based test would have called it a bug.

  Four `kimi_code` events are pinned as known exceptions (`UserPromptQueued`,
  `PermissionRequest`, `StopFailure`, `Interrupt` — the open `kimi_code.py:~50`), with a
  second test asserting they are *still* silent so the exception expires if it stops being
  true. Pinned rather than fixed: the remedy is a design choice between unmapping them and
  correcting the matrix claim, and that is not mine to make silently.

- **VS Code Copilot's hooks never ran on Windows** — the identical defect fixed for Codex in
  #52, found in the vendor's source before it cost a capture session. `hookExecutor.ts`'s
  `getShellCommand` spawns `powershell.exe -ExecutionPolicy Bypass -NoProfile -NoLogo
  -Command <hookCommand>` whenever `ComSpec` is `cmd.exe` — the Windows default — and
  PowerShell will not RUN a line beginning with a quoted path: it parses as a string
  expression, so nothing executes. Every command agentseam installs begins with a quoted
  interpreter path. Installs now also emit the vendor's own `windows` platform override
  (`normalizeHookCommand` in `hookSchema.ts`) carrying PowerShell's `&` call operator, while
  `command` keeps the POSIX form so the exact interpreter path that installed the hook
  survives. The shared rule now lives in one place (`adapters/_windows.py`) rather than in
  two copies that could drift.

- **Every `prompt_submit` and `stop` deny on Claude Code was silently discarded.**
  `respond()` emitted `hookSpecificOutput.permissionDecision` at every event. A live
  response-contract experiment against Claude Code 2.1.247 (Windows, 2026-08-28) settled
  what each event actually reads:

  | event | `{"decision": "block"}` | `hookSpecificOutput` | exit 2 |
  |---|---|---|---|
  | `UserPromptSubmit` | honoured | **ignored** | honoured |
  | `Stop` | honoured | **ignored** | honoured |
  | `PreToolUse` | — | **honoured** | — |

  So the handler refused, the dispatcher reported a block, and the prompt reached the model
  anyway — on the most-used adapter in the matrix. The verdicts come from the agent's own
  behaviour, not the hook's claim: at `UserPromptSubmit` the trial prompt asked the agent to
  write a marker file and under `hookSpecificOutput` the file appeared; at `Stop` the agent
  carried on and the hook re-fired with `stop_hook_active` set.

  `prompt_submit` and `stop` now emit the top-level `{"decision": "block", "reason": ...}`,
  with `ask` and `rewrite` degrading to a block that names the degradation. `exit 2` works
  at both and is deliberately not used — it collapses to 1 under the PowerShell wrapper some
  vendors apply (which is what made the exit-code path useless on Codex/Windows) and it
  leaks the hook's full command line into the UI. `pre_tool` keeps `permissionDecision`, and that
  was checked in the same round rather than assumed — a deny there blocked the `Write`
  outright, and the agent's next `Bash` call too. So all three blocking events this row
  claims now rest on an observation rather than on inference from the other two. The
  observation-only events get silence instead of a verdict nothing read.

  Documentation could not settle this. Two reads of the vendor's own hooks page disagreed,
  and one of them said these events had no JSON decision control at all — which is why the
  fix waited for a live run rather than a third reading.

- **Junie's gate emitted a decision word the vendor does not accept.** `respond()` returned
  `{"decision": "deny"}` at `PreToolUse`, `UserPromptSubmit` and `PermissionRequest`. Both
  places this repository records Junie's gate vocabulary — the adapter's own module
  docstring and its matrix note — give it as **allow / ask / block**, and `respond()`'s own
  `Stop` branch already spelled it `block`; only the permission branch said `deny`, a value
  nothing here records Junie as understanding. Junie **fails open** (non-zero exits other
  than 2 are warnings and execution proceeds), so an unrecognised decision value at the
  strongest gate in the matrix is not a louder refusal — it is no refusal at all, and every
  deny and every degraded rewrite went through. `ask` was already correct and is unchanged.
  The tests that pinned `deny` were pinning the bug, including one named
  `test_block_and_ask_are_native`.

- **The capture probe answered in the wrong agent's dialect, and that blocks work.** The
  probe chose its response dialect from `sys.argv[1]` — the label it was *installed* under
  — rather than from the payload in front of it. Cursor loads Claude Code-format hooks as
  well as its own (confirmed live 2026-08-27: with both `.cursor/hooks.json` and
  `.claude/settings.json` present, every event fired **twice**, once per config), so a
  probe installed as `claude_code` really does receive Cursor's own `preToolUse` payload —
  and answered it with `hookSpecificOutput`, which Cursor does not read. That is
  indistinguishable from silence, and this probe's own source already records that silence
  at a Cursor permission gate is treated as a **refusal** and blocks the user's real
  command (witnessed live on Windows, where it blocked the very command reading the capture
  report). The responding adapter is now chosen by `adapters.detect(payload)`; `argv` still
  attributes the *record*, which is how the double-fire was spotted in the first place. Two
  guards on the fallback: when `detect()` declines on a genuine tie (tabnine/gemini_cli
  share an envelope by design) the argv label is used only if that adapter actually
  `claims()` the payload, and an event resolving to `UNKNOWN` is never answered at all —
  there is no recorded output contract for an event we cannot name.

- **Cursor's read gate dropped the file text it was handed.** `beforeReadFile` (and
  `beforeTabFileRead`) put the file's contents at the top level of the payload, with no
  `tool_input` and no `edits` — the shape `tests/payloads.py`'s own committed `CU_READ`
  fixture carries. `_content_of` read only those two nested locations, so `event.content`
  was `None` on the one gate that can still stop a secret being read into the model's
  context: a handler written as `"TOKEN" in (event.content or "")` — the pattern
  `dispatch.py`'s own docstring advertises — saw nothing and allowed. `path` already read
  the same payload's top-level `file_path`; only content was missed.
- **Cursor's prompt gate was installed fail-open.** `hook_config()` set `failClosed` by
  asking `name in _PERMISSION_GATES`, but that set answers a different question — which
  gates speak the `{"permission": ...}` dialect. `beforeSubmitPrompt` is a real gate that
  speaks `continue` instead (`respond()` has a branch returning `{"continue": false}` on a
  deny), so it fell through the gap. Cursor fails **open** by default, so a prompt guard
  that crashed or was missing silently permitted the prompt it was installed to stop — on
  the one agent whose matrix row rates `prompt_submit` `fail-configurable`, i.e. our choice
  to make. The two meanings are now separate sets.

- **VS Code Copilot's hooks file was never parseable, and its events were the wrong
  vendor's** -- four defects found by reading microsoft/vscode from a clone rather than
  from the docs, each of which failed silently.
  (1) *`agentseam install vscode_copilot` wired nothing at all.* `hook_config()` emitted
  `{"version": 1, "hooks": [{"event": ..., "command": ...}]}`. VS Code's
  `parseCopilotHooks` iterates `Object.keys(root.hooks)` and resolves each key to a hook
  type; over a **list** those keys are `"0"`, `"1"`, `"2"`, which resolve to nothing and
  are skipped. The file parses, nothing is reported, and zero hooks are installed. The
  shape is now `{"hooks": {"PreToolUse": [{"type": "command", "command": ...}]}}`, and the
  top-level `version` is gone -- `hookFileSchema` keys its `if/then` on that field and its
  presence selects the Copilot CLI branch, which requires `bash`/`powershell` and rejects
  `command`.
  (2) *Event names were the other product's.* `HOOKS_BY_TARGET` in `hookTypes.ts` carries
  two maps: VS Code agent mode uses PascalCase (`PreToolUse`, `UserPromptSubmit`, `Stop`
  ...), identical to Claude Code's, and the GitHub Copilot CLI uses camelCase
  (`preToolUse`, `userPromptSubmitted`, `agentStop` ...). This adapter used camelCase
  everywhere, so it wrote CLI names into VS Code's own file and **claimed only camelCase
  payloads -- meaning it never claimed a real VS Code payload**. Those went to
  `claude_code` alone and were answered in Claude Code's dialect, which happens to match at
  PreToolUse and matches nowhere else. Both spellings now parse; `timestamp`, which
  `chatHookService.executeHook` merges into every VS Code payload, is what separates them.
  `SessionStart` stays deliberately ambiguous: Tabnine sends `timestamp` too and shares
  that one event name, and both agents are `detect` there, so declining costs no gate.
  (3) *`tool_failure` was an event no vendor has.* `postToolUseFailure` is in neither map
  and is not a `HookType`; the config key resolved to nothing and was dropped. It is
  removed from the adapter and from the matrix row, which had been advertising it.
  `Stop`, `SubagentStart` and `SubagentStop` -- real events that were missing -- are added.
  (4) *One gate shape at every event.* `respond()` emitted the PreToolUse
  permission-decision JSON everywhere. Elsewhere that shape is not merely ignored:
  `UserPromptSubmit` and `PostToolUse` read a **top-level** `{decision: "block", reason}`,
  `Stop`/`SubagentStop` read the same two fields **nested** in `hookSpecificOutput` and
  discard the block if `reason` is empty, and `SessionStart`/`SubagentStart` run under
  `ignoreErrors: true` where even exit 2 is swallowed. A deny at prompt_submit was theater:
  the hook reported a block and the prompt reached the model anyway. `hookEventName` is now
  echoed from the payload rather than hardcoded to `PreToolUse`, because `_toHookResult`
  strips `hookSpecificOutput` outright when it does not match the event being run.
- VS Code Copilot's `post_tool` output is read from `tool_response`, the key
  `IPostToolUseHookCommandInput` actually declares. `tool_output` is Claude Code's key,
  assumed here, so `event.output` was `None` on every real PostToolUse payload and an
  output-inspecting policy was silently dead on this agent.

- **What Codex actually sends, from the first live capture of it (36 payloads, 2026-08-28)**
  -- two claims corrected against real traffic rather than inference.
  (1) *The write vocabulary was fiction.* `parse()` read `file_path`, `content`,
  `new_string`, `new_str` and `edits` -- Claude Code's write vocabulary, copied across on the
  assumption Codex shared it. The capture saw exactly two tool names, `Bash` and
  `apply_patch`, and **both carry only `tool_input.command`**. `apply_patch` is the
  file-writing tool and the patch text rides inside that command string, so `event.path` and
  `event.content` are `None` on every real Codex write: a handler written as
  `"SECRET" in (event.content or "")` never fires here, and a content policy has to gate on
  `event.command` instead. `new_string`/`new_str`/`edits` are removed (Codex has no MultiEdit
  and no payload ever carried them); `content`/`file_path`/`path` stay only as a generic
  fallback for MCP tools, which this capture did not exercise. The `CX_WRITE` fixture was an
  invented `Write` + `{file_path, content}` shape and is replaced with the captured
  `apply_patch` one.
  (2) *A real Codex `SessionStart` was claimed by claude_code.* Codex stamps `turn_id` on
  every mapped event except `SessionStart`, which is not turn-scoped --
  `SessionStartCommandInput` is `deny_unknown_fields` and defines exactly `session_id`,
  `transcript_path`, `cwd`, `hook_event_name`, `model`, `permission_mode`, `source`, every
  one of which Claude Code also sends. `claims()` required `turn_id`, so codex_cli rejected
  its own payload and claude_code claimed it alone: `detect()` answered confidently in the
  wrong dialect, which Codex rejects and therefore fails open. codex_cli now claims that
  shape too, making `detect()` decline as ambiguous -- the same posture tabnine and
  gemini_cli already take, and the honest one when two vendors are genuinely
  indistinguishable. A consumer resolves it by naming the agent.
- **Codex CLI hooks never ran on Windows, and their responses were rejected everywhere
  else** -- both found by finally getting a live capture out of a real Codex CLI 0.150.1
  install, and both fixed against the vendor's own source rather than inference.
  (1) *Nothing executed on Windows.* Codex runs hook commands through PowerShell there,
  where a command line beginning with a quoted path (`"C:\...\python.exe" "script.py"`) is
  parsed as a string expression, not an invocation -- a parse error, so the hook never ran.
  Every event failed with a bare "hook exited with code 1", and appending `> file 2>&1` to
  the command produced no file at all, which is what proved the line never reached
  execution. `install()` now also emits Codex's own `commandWindows` override
  (`HookHandlerConfig::Command` in `config/src/hook_config.rs`, preferred over `command` on
  Windows at `discovery.rs:512`) carrying the `&` call operator. That keeps `command` as the
  exact interpreter that installed the hook, rather than trading a verified path for a bare
  `python3` and hoping PATH resolves it.
  (2) *Responses were invalid at every event except a denied pre_tool.* `respond()` sent the
  PreToolUse `hookSpecificOutput.permissionDecision` shape everywhere, but each per-event
  output struct in `hooks/src/schema.rs` is `#[serde(deny_unknown_fields)]`: a key that event
  does not define does not get ignored, it makes Codex reject the entire response. Witnessed
  live as "hook returned invalid user prompt submit JSON output" on every single prompt.
  `respond()` is now event-aware, matching the matrix row and the vendor structs: `pre_tool`
  keeps the permissionDecision gate; `prompt_submit` and `stop` use the top-level
  `{"decision": "block", "reason": ...}` their structs actually define; the observation-only
  events define no verdict field and now stay silent. A bare allow is silence everywhere too
  -- `output_parser.rs` rejects `permissionDecision: "allow"` unless it carries
  `updatedInput`, and a rejected response is a hook error, which fails OPEN. The first real
  Codex payload this project has ever held is recorded as a fixture; it confirmed the
  PascalCase event names live and showed `permission_mode`/`transcript_path` are shared with
  Claude Code, leaving `turn_id` as the only observed discriminator.
- **Codex CLI's event names were the wrong casing everywhere: config file, outgoing
  response, and incoming-payload detection.** `codex_cli.py` believed Codex's hook events
  were camelCase ("preToolUse"), sourced from a `HookEventName.ts` binding that turns out to
  belong to the App Server's separate IDE-facing JSON-RPC protocol, not the plain CLI
  hook-subprocess dialect this adapter actually speaks. Verified against the real source
  (`openai/codex: config/src/hook_config.rs`, `hooks/src/schema.rs`,
  `hooks/src/engine/output_parser.rs`): Codex's hooks.json config keys, its runtime wire
  payload's `hook_event_name` value, and its expected response's `hookEventName` are all
  PascalCase, the same as Claude Code's. Three consequences, all fixed: (1) `hook_config()`
  wrote `{"preToolUse": [...]}` into `.codex/hooks.json` -- Codex's `HookEventsToml` only
  recognises its twelve PascalCase-named fields and silently drops anything else (no
  `deny_unknown_fields`), so the file parsed fine and Codex loaded *zero* hooks from it, no
  warning, no error, `agentseam install codex_cli` reporting success while wiring nothing.
  (2) `EVENT_MAP` never matched a real payload's `hook_event_name`, so `claims()` never
  recognised genuine Codex CLI traffic. (3) `respond()` echoed the wrong-cased value back in
  `hookSpecificOutput.hookEventName`. Fixing (2) surfaced a second, previously-masked bug:
  while matching stayed broken by the casing typo, `permission_mode` had quietly stopped being
  a safe discriminator between Codex and Claude Code (a live-captured Claude Code payload
  carries it too) without anything noticing, since codex_cli never claimed a real payload to
  test it against. `claims()` now keys on `turn_id` alone, the one field still unrefuted by a
  real payload. Also fixed while cross-referencing the real parser:
  `respond()`'s ASK branch emitted `permissionDecision: "ask"`, a value Codex's own
  `output_parser.rs` explicitly treats as an invalid hook response (`"PreToolUse hook returned
  unsupported permissionDecision:ask"`) -- and an invalid hook response fails OPEN, so asking
  silently allowed exactly what the handler wanted confirmed. ASK now degrades to DENY with an
  explanatory reason instead. `examples/generated/codex_cli.md` regenerated.
- **`install()`'s ownership marker broke Codex CLI's hooks file outright**: `_mark()` tagged
  every dict with a `hooks` key, including the top-level container `hook_config()` returns,
  so `agentseam install codex_cli` wrote `{"_agentseam": "...", "hooks": {...}}`. Codex CLI
  (witnessed live here, 2026-08-27) refuses to parse the whole file over that one unexpected
  top-level key -- "unknown field `_agentseam`, expected `description` or `hooks`" -- so
  *every* hook silently never fires, not just ours; the install reports success and wires
  nothing. This is a known Codex bug independent of this project (openai/codex#30397, Codex
  < 0.143.0 rejecting an unexpected top-level `description` the same way, fixed by #30229) --
  chock's own Codex plugin emitter already works around it by never writing a top-level key
  besides `hooks`. `_mark()` now tags only a dict reached as a *list item* (where every
  adapter's owned entries actually live), never a container reached by plain dict traversal,
  so the top level is never touched for any agent. Regression tests assert the marker never
  appears at the top level for every JSON-config agent, and that codex_cli round-trips
  install/uninstall correctly.
- `tools/capture.py` could not run as a script at all: `main()` builds the `report`
  subcommand's parser with `cmd_report`, but the `from capture_report import ... cmd_report`
  line sat *after* the `if __name__ == "__main__": sys.exit(main())` guard, so running
  `python3 tools/capture.py <anything>` raised `NameError: name 'cmd_report' is not defined`
  before a single argument was parsed -- the exact tool `tools/VERIFY.md` walks a verifier
  through running first. Moved the import above the entry-point guard, keeping it after every
  other name in the module is bound (the reason it was pushed to the bottom in the first
  place) so `capture_report`'s own lazy `from capture import ...` still finds a fully
  initialized module.
- Antigravity's `respond()` Stop branch treated ASK and REWRITE identically to DENY, emitting
  `{"decision": "continue", "reason": "<handler's raw reason>"}` with no degradation note --
  unlike the gate branch just below it, which already annotates both. A handler asking for
  confirmation or a rewrite at Stop was unconditionally re-entered into the work loop with a
  reason that read as though it had asked to keep working; the user never learned
  confirmation was needed or that the change could not be expressed there. Now annotated the
  same way the gate branch already is.
- Antigravity's `stepIdx` -- the module docstring's own named pre/post correlation key -- was
  never plumbed into `event.tool_use_id`, which stayed `None` on the one agent that names a
  correlation field at all. A handler timing a gate decision against its post-tool result, or
  verifying a denied call produced no output, had nothing to key on.
- Tabnine's `respond()` decided whether to speak from `event.raw["hook_event_name"]` alone --
  `respond()` is public adapter API, and a consumer who replays a captured event or builds
  one directly (`raw` defaulting to `{}`, as other adapters permit) got silence at a real
  blocking event instead of the deny they returned. Now checks `event.event` against the
  four blocking events with a canonical mapping first, falling back to the raw vendor name
  for the two (`BeforeModel`/`AfterModel`) that have none.
- Junie's `PermissionRequest` -- the event whose inverted default (silence approves) is the
  adapter's headline hazard -- cannot be wired by `install()` on its own, since it shares
  canonical `pre_tool` with `PreToolUse` and `REVERSE_EVENT_MAP` names only one vendor event
  per canonical one. Nothing said this was deliberate rather than a coverage gap. Documented
  in the docstring and matrix note: bundling the two under one `pre_tool` install would hand
  a consumer an approve-by-default gate they did not ask for, so it must be wired by hand.
- **Claude Code's matrix row claimed `enforced` -- the strongest claim in the whole
  vocabulary -- at `pre_tool` and `prompt_submit` with no basis anywhere in this project**:
  not the docstring, not the note, not the evidence record, not the CHANGELOG. Every other
  agent's fail-mode claim is justified in its note; this was the one unsupported exception,
  and a consumer filtering for `enforcement_level == "enforced"` to pick a sole barrier
  would trust a guard that, if it crashed, may silently allow the very thing it was
  installed to stop. Downgraded to `FAIL_OPEN` (`best-effort`) pending a live observation
  that would justify closing it back up. `pre_compact`'s `block=True` had the same problem
  and is now `detect`-only. `examples/generated/claude_code.md` regenerated.
- VS Code Copilot's `FILE_WRITE_TOOLS` constant (`create_file`/`edit_file`/`apply_patch`) was
  declared and read by nothing, misleadingly implying write-tool-specific content extraction
  that does not exist -- `parse()`'s generic branch reads `content`/`newText`/`new_str`
  regardless of tool name. Removed the dead constant. The underlying gap it named -- neither
  `edit_file`'s nor `apply_patch`'s actual `tool_input` shape has been recorded from a real
  payload or the cited vendor source -- is left for a live capture rather than guessed at; a
  wrong key would silently read the wrong field.
- Devin's matrix row claimed `pre_compact` coverage by mapping `PostCompaction` onto
  canonical `PRE_COMPACT` -- but `PostCompaction` fires AFTER compaction, the adapter's own
  docstring already said so. A handler wired at `pre_compact` to flush or snapshot context
  before it is discarded -- the reason the event exists -- ran once the context was already
  gone, and `install('devin', ['pre_compact'])` silently wired the wrong moment. Left
  unmapped: `parse()` reports `PostCompaction` `UNKNOWN` rather than claim a "before" gate
  that is actually "after"; `install` now refuses `pre_compact` for devin with an actionable
  error instead of wiring it wrong. `examples/generated/devin.md` regenerated.
- Cursor's `postToolUseFailure` was missing from `_POST_HOC`, so a deny/ask at a failed
  tool call returned silence instead of the `{"additional_context": "observed after the
  fact..."}` detection record its sibling `postToolUse` gets for the identical fact (the
  call already happened). A policy flagging failed commands lost its only signal on Cursor.
  `examples/generated/cursor.md` regenerated.
- The matrix's `codex_cli` note still listed `model` among the fields that separate its
  payload from Claude Code's, while `codex_cli.claims()`'s own docstring says the opposite:
  `model` stopped counting as a discriminator because Cursor sends it too, and claiming on
  it made every real Cursor payload ambiguous. A maintainer trusting the (source-of-truth)
  note over the code could re-add `model` to `claims()` and reintroduce that exact
  regression. Reworded to match what the code actually does.
  `examples/generated/codex_cli.md` regenerated.
- Codex CLI's `respond()` dropped `decision.reason` on a REWRITE: the emitted JSON carried
  only `allow` + `updatedInput`, unlike `claude_code.respond` which already includes
  `permissionDecisionReason` when a rewrite has one. A handler explaining WHY a write was
  altered (e.g. "secret redacted; use env var") reached Codex with the changed content and
  no explanation. `examples/generated/codex_cli.md` regenerated.
- `tools/redact.py`'s `MAX_ENUM_LEN=48` destroyed real MCP tool names: `mcp__<server>__<tool>`
  routinely exceeds 48 characters, so a capture session gating MCP calls lost WHICH tool
  fired -- reduced to `<str:NN>` -- on exactly the surface several matrix rows most need
  verified. Tool-name-shaped keys (`tool_name`, `toolName`, `name`, `mcp_server_name`) now
  get a 128-char cap; other structural keys, and actual prose reusing one of these key
  names, are unaffected.
- Windsurf's two MCP events (`pre_mcp_tool_use`/`post_mcp_tool_use`) stored the constant
  vendor event name in `event.tool` instead of the MCP tool identity, so a cross-agent
  handler written as `event.tool in RISKY_TOOLS` (works on `claude_code`/`devin`) could
  never match a Windsurf MCP call -- `event.tool` was always the same string. `event.tool`
  now carries `<server>/<tool>` for these two events (per the real installation's own
  payload shape). Blocking and the vendor event name in log messages, which used to be
  read off `event.tool`, are now derived from `event.raw` instead so this does not regress.
  Separately, `install('windsurf', ['pre_tool'])` wired only `pre_run_command` --
  `pre_mcp_tool_use`, a documented BLOCKING gate mapped to the same canonical `PRE_TOOL`,
  was never wired by anything, so a `pre_tool` policy silently covered shell commands but
  not MCP tool calls. `hook_config` now wires both. `examples/generated/windsurf.md`
  regenerated.
- Claude Code's `InstructionsLoaded` and `FileChanged` carry no `tool_input` at all --
  `file_path` (and, for `InstructionsLoaded`, `content`) sit at the top level instead, per
  the project's own recorded example payloads. `parse()` only ever read from `tool_input`,
  so `event.path` (and `event.content`) were always `None` for both events -- a policy
  gating instruction-file loads or watched-file changes by path or content never fired.
  `examples/generated/claude_code.md` regenerated to reflect the fix.
- Kimi Code and Junie both claim Claude Code's wire protocol exactly (their own docstrings
  say so), but `parse()` in each read only `content`/`new_string` -- so MultiEdit's
  `edits[].new_string` and NotebookEdit's `new_source`/`notebook_path` were dropped, and a
  content policy that already works on claude_code's MultiEdit/NotebookEdit went blind on
  these two. Mirrors the fallback chain claude_code.parse already uses.
- `install` could **destroy a user's entire config**. `_load` returned `{}` on any parse
  failure, so the fragment was merged into an empty object and written back, discarding
  everything the file held. For Junie, whose `config.json` is the whole CLI configuration
  rather than a hooks-only file, a single stray byte -- a UTF-8 BOM from a Windows editor, a
  trailing comma, a half-saved edit -- cost the user their entire config. `_load` now
  tolerates a BOM (utf-8-sig, mirroring the runtime stdin fix) and raises `ConfigUnreadable`
  on anything still unparseable rather than returning `{}`, so `install` and `uninstall`
  stop and preserve the file instead of overwriting it. `installed()` stays a safe query and
  reports "not present" rather than raising -- including its TOML branch, which read the file
  with no guard and so crashed the query on a non-UTF-8 or unreadable config. This protected
  every JSON-config agent, not just Junie.
- Claude Code's `NotebookEdit` is listed in `WRITE_TOOLS`, so the adapter claims to gate it,
  but its cell body arrives as `new_source` -- a field `parse()` never read -- so
  `Event.content` was `None` and a content policy (secret scan, memory guard) saw nothing at
  a notebook write. Now read. MultiEdit and the other write tools were already handled; only
  NotebookEdit was dropped.
- A policy `reason` containing any character the platform console cannot encode crashed the
  response write before the exit code was emitted -- the output twin of the stdin BOM bug.
  On a Windows cp1252 console an emoji or a non-Latin word in a deny reason raised
  UnicodeEncodeError inside `run()`; for Windsurf, whose only block signal is the exit code,
  the process then exited 1 instead of 2 and the action proceeded, and for every
  JSON-dialect agent the deny body never reached stdout. Both fail OPEN. `run()` now writes
  UTF-8 bytes through the stdout buffer, so no policy reason can crash the gate.
- VS Code Copilot parsed `userPromptSubmitted` to `prompt_submit` but never read the prompt
  text, so `event.prompt` was `None` and any prompt-based policy on this agent was silently
  dead. Its envelope-twins claude_code and gemini_cli both read `prompt`; now it does too.
- **13 of the 15 shipping payloads that render the published vendor pages resolved to the
  wrong adapter, and Tabnine's gates were dead.** Gemini CLI claimed on
  `client_type in (None, ...)` -- the absence of somebody else's nameplate -- and its own
  payload is a strict subset of the four vendors that share its event names, so it swallowed
  every unlabelled payload. A `deny` at Tabnine's `pre_tool`, `prompt_submit` or `stop`
  produced *silence* under auto-detection. Gemini now defers to any adapter holding positive
  proof (Tabnine's `timestamp`, Junie's `project_path`, Devin's `prompt_id`, Codex's
  `turn_id`, Claude Code's observed markers), and Claude Code defers to `timestamp` for the
  same reason it already deferred to the other two. The shipping Claude Code payloads now
  carry `transcript_path` and `permission_mode`, which every live payload had -- without
  them the corpus could not exercise the discrimination the adapter relies on, which is how
  a docs-era corpus agreed with a broken rule all the way to production.
- The collision test walked `tests/payloads.py` and never `examples/scenarios.py`, so the
  corpus that generates the published docs was unchecked. It is checked now, with the two
  genuinely irreducible cases pinned and a second test that fails if a pinned exception
  stops being true.
- `agentseam install all` crashed with a traceback and wired nothing -- including both
  commands the example docstrings document. At least one of twelve agents lacks a hook for
  any given event set, and `install()` raising for an unwireable event is deliberate; `all`
  propagating that raise let one agent's gap take down the eleven that could be wired. It
  now mirrors the permissions primitive: wires what can be wired, names each skipped agent
  with the events it lacks on stderr, and exits non-zero so a script still notices.
- **Claude Code detection was broken against current builds, and the payloads went to the
  wrong adapter.** `claims()` treated `prompt_id` as proof a payload was Devin's rather than
  Claude Code's; Claude Code now sends it on nearly every event. A live capture claimed 4 of
  42 real payloads -- and the other 38 were claimed by Devin, alone, so `detect()` returned
  "devin" with no ambiguity to stop it. A `deny` then rendered as `{"decision": "block"}`,
  which Claude Code does not read: the gate was silently open on the one agent whose row
  says `live-run`. Both adapters now discriminate on fields *observed* from Claude Code
  instead of on a field it was assumed to lack, and the fixture corpus gained payloads
  shaped like the ones a real session produces.

### Added
- `live-run-partial`, a sixth `verified.basis` value, and an `observed` list on the evidence
  record naming the canonical events actually seen fire. Cursor's row is the first to use
  both: 120 real payloads across four capture sessions on Cursor 3.17.8 observed 6 of the 11
  events it claims. Neither existing word was true -- `vendor-docs` would understate a row
  somebody really ran, and `live-run` would let a consumer filtering for observed rows rely
  on a gate nobody has seen fire. The same reasoning that produced `enforceable`.
  `matrix.observed(agent)` exposes the list; three invariants keep it honest (a partial row
  must name events, may only name events the row claims, and may not be missing none).
- The capture report states the agent version it observed. Redaction already let it through
  -- `cursor_version` is on the structural allowlist and a version string is enum-like -- but
  the report printed only key *paths*, so the one fact a `verified` matrix record requires
  sat in the capture file unread and was asked for by hand three sessions running.
- `capture.py conflicts` names every config in a repo that fires the probe, and exits
  non-zero when more than one does. `install` warns about the same thing while it is still
  cheap to act on.

### Fixed
- The report called an unlabelled payload "No adapter for this agent yet", which reads as a
  thirteenth vendor when it is a labelling miss. Witnessed live: 27 payloads labelled
  `cursor` beside 26 labelled `?`, near 1:1 -- because Cursor also loads Claude Code-format
  hooks, so a leftover `.claude/settings.json` entry fired the same probe on the same events
  without the agent argument. The report now says so and points at `conflicts`.
- Concurrent probes tore records in half. Cursor runs subagents in parallel -- its payloads
  carry `is_parallel_worker`, `subagent_id` and a `subagentStart` event -- so several probe
  processes appended to one capture file at once and their buffered writes interleaved.
  Witnessed live: two records split mid-string, and `report` crashed on the first fragment,
  taking 122 good records with it. Each probe now writes its own `captured.<pid>.jsonl` with
  a single `os.write()`, and the loader reads every shard, skips any line that is not whole,
  and reports how many it skipped rather than presenting a partial capture as a complete one.
  (The entry above shipped in #24 describing code that did not: the commit carried only the
  changelog and the runbook. The code landed in #25.)
- The capture probe blocked a real command. Cursor's permission gates expect
  `{"permission": "allow"}` on stdout and treat a silent hook as a refusal -- witnessed
  live on Windows, where the probe's silence made Cursor reject the very command that was
  trying to read the capture report. "Always allows" meant "exits 0", and exit 0 is not an
  answer everywhere: the probe now replies allow in the agent's own dialect through the
  adapter's `respond()`, stays silent where silence is the documented protocol, and the
  witnessed behaviour is recorded in Cursor's matrix note (silence blocks, so the
  documented fail-open covers less than any-hook-problem).
- On Windows, a UTF-8 BOM on stdin turned every payload into mojibake under the console
  locale (cp1252), `json` failed at line 1 column 1, and the dispatcher allowed everything
  while the consumer believed it was gating. Witnessed live: a real Cursor session on
  Windows fired 115 hook events and the capture probe recorded every one of them only as a
  length. The fix is chock's, ported with its provenance: read bytes and decode
  `utf-8-sig` ourselves (`utf-16` as a fallback in the probe), never the platform locale.
- The capture probe threw away the evidence of why a payload did not parse -- a length
  cannot be diagnosed. Unparseable input now records shape-only facts: byte count,
  encoding that succeeded, BOM, first-character class, line counts. Still nothing of the
  content.
- The capture probe read the agent it was recording from an environment variable that
  `install` never set, so every payload was filed under `?` and the report could not hold
  them against any adapter. The agent name now rides as argv, wired at install time.
- The capture kit wired an unquoted interpreter path, which never launches when Python
  lives under a path with a space -- indistinguishable at capture time from a vendor whose
  hooks do not fire. Interpreter and probe path are now double-quoted, shell-agnostic
  between POSIX shells and cmd.exe (also chock's fix).
- An unmapped vendor event was answered four different ways across the adapters, and the
  most common was the worst: five relabelled it as the nearest canonical event, so a
  `TeammateIdle` payload reached a handler as `pre_tool` and invited a pre-tool policy to be
  evaluated against something that was not one. Two returned a non-canonical value and two
  raised, taking the hook down (and most agents fail open on a crashed hook). Every adapter
  now reports `contract.UNKNOWN`, which sits outside `EVENTS` so a handler matching the
  vocabulary cannot match it by accident, and the dispatcher allows without calling the
  handler at all.
- VS Code Copilot could parse `postToolUseFailure` and the matrix claimed `tool_failure`,
  but the hand-kept list in `claims()` had never included it — so real tool-failure payloads
  were claimed by no adapter, and an unidentified payload is allowed through. The claimable
  set is now derived from `EVENT_MAP` rather than kept by hand.
- The pre-commit hook did not watch `examples/vendor_payloads.py`, the file most likely to
  be edited for a docs change.
- VS Code Copilot's adapter told itself apart from Cursor only by fields belonging to
  Cursor's schema, and rested on `model` in particular — so a Cursor payload without it
  was claimed by both, which makes detection ambiguous and lets the dispatcher allow what
  it was gating. Found while writing the vendor examples, whose scenario omitted the
  field. Each vendor now has several markers rather than one.
- Primitives 3 and 4 knew nothing about nine agents the matrix knows, including four that
  had gained hook adapters since those modules were written. They were absent from both
  the recorded and the unrecorded tables, which reads as "nothing to say here" when the
  truth is "nobody looked" — the exact failure those modules exist to prevent. Both tables
  are now exhaustive, and a test asserts recorded + unrecorded == the matrix, so an agent
  joining the matrix fails until somebody records what its config and packaging can do.
- Gemini CLI claimed any payload whose event name it recognised, including `SessionStart`
  — which Claude Code, Devin and Kimi Code all spell the same way. A Kimi payload was
  therefore claimed by two adapters at once. Adapters now decline a payload that names a
  different client: a positive self-identification beats a shared event name.
- Adapters explaining a degraded outcome read `Decision.evidence["degraded_from"]` rather
  than the outcome they were handed, via a new `contract.degraded_from()`. A rewrite that
  the dispatcher reduced to `ask`, then blocked by an agent that cannot prompt, was being
  reported as a failed confirmation request — and it was never a confirmation request.
  Affected Cursor, Devin, Grok and Antigravity.
- Detection collision: Codex CLI claimed any payload carrying `model`, which Cursor's base
  hook schema sends on every event — so every real Cursor payload was ambiguous between
  the two adapters, and an unidentified payload is allowed through. Codex now claims only
  on `turn_id`/`permission_mode`, and Cursor requires one of its own base-schema fields on
  the event names it shares with Codex.
- Devin reuses Claude Code's event vocabulary; `claude_code.claims()` no longer claims a
  payload carrying Devin's `prompt_id`.
- Cursor `preToolUse` nests the target in `tool_input`, so `Event.path` was `None` on
  exactly the gate that can still stop a write.
- Cursor degradation messages replaced the handler's own reason instead of adding to it.

### Added
- `ARCHITECTURE.md`, hand-written: the layering boundary between primitives and policy,
  why `UNKNOWN` sits outside the event vocabulary, why detection must never guess between
  two adapters (with the four collisions found so far), how lossy translation is reported
  in all four primitives, and what each constraint costs. Deliberately not generated —
  the drift check that keeps `examples/generated` honest works because that output is
  deterministic, and prose is not.
- Canonical 12-event lifecycle vocabulary, normalized `Event`, and `Decision`
  (allow / deny / ask / rewrite).
- Capability matrix as data, with per-row verification provenance and honest
  enforcement levels (enforced / best-effort / detect / none).
- Adapters: Claude Code, Cursor, GitHub Copilot (VS Code agent mode / CLI), Gemini CLI,
  OpenAI Codex CLI, Windsurf.
- Complete agent coverage: 15 agents in the capability matrix, every one also reachable
  by instruction files. New `unadapted` tier distinguishes 'we have no adapter' from
  'this agent exposes no hooks'.
- Dispatcher with honest degradation: a `rewrite` on an agent that cannot rewrite
  becomes `ask`, never a silent pass-through.
- Idempotent, ownership-marked hook installation; surgical uninstall.
- CLI: `agents`, `matrix`, `doctor`, `install`, `uninstall`.
- Instruction files (primitive 2): the 14-agent map, `plan`/`write`/`remove`/`discover`,
  and an `instructions` CLI command. Writes a marker-delimited managed block so
  human-authored content is never clobbered, and prefers the shared AGENTS.md over
  per-agent copies.
- Permission config (primitive 4): per-agent config-file map with precedence, a
  capability model recording which of allow/ask/deny each agent's config can actually
  express, capability-based `Rule`s, and per-agent renderers. `plan()` returns both the
  native fragment and every rule the agent has no faithful way to state, so a policy can
  never silently render into something weaker; `agentseam permissions` exits non-zero
  when a rule would not have been enforced.
- Packaging (primitive 3): per-agent bundle layouts, a `Bundle`/`Part` model, and
  `plan()` rendering a bundle into the exact files each agent expects. `same_path_for()`
  reports the parts whose path is identical across formats (skills, subagents and hooks
  are byte-identical between a Claude Code plugin and a Gemini CLI extension; commands
  are not), and `also_reads()` records the folders one agent reads from another's layout.
- Cursor: full hook surface from vendor documentation. `preToolUse` is generic (every
  tool, not just shell) and carries `updated_input`, so Cursor is now block+rewrite
  including on file writes; `beforeReadFile`, `postToolUseFailure`, subagent and Tab
  events added. `hook_config()` sets `failClosed: true` on every gate it installs.
- Devin CLI adapter: block, rewrite and context injection over its Claude Code-compatible
  hook format, writing `.devin/hooks.v1.json`.
- New `enforceable` enforcement level and `FAIL_CONFIGURABLE` fail mode, for a surface
  that fails open by default but can be told to fail closed.
- Grok CLI adapter: block on PreToolUse (its only blocking event), fail-open, no rewrite.
  Detected by its unique pairing of a camelCase `hookEventName` key with PascalCase values.
- Antigravity adapter: block on PreToolUse and refusal-to-stop on Stop. Its payload carries
  no event name at all, so the event is inferred from shape, with ties broken toward the
  gate.
- Kimi Code CLI adapter: block on PreToolUse, UserPromptSubmit and Stop — the only three
  of its twenty events whose return value reaches the main flow. Fail-open, no rewrite.
- TOML config support in `install`: a marker-delimited block appended to the user's
  settings file, with every byte outside it preserved. Kimi Code's `[[hooks]]` live in
  `config.toml` alongside everything else the user configures.
- Generated vendor examples: `examples/generated/` has a page per adapted agent showing
  the same situation — an agent about to write a secret into a file it reads back — in
  that vendor's dialect: the config `install` writes, the normalized event, and every
  decision on the way back including the ones reduced because the agent cannot express
  them. Produced by `examples/generate.py` from the real code paths, with a test and a CI
  job that fail on drift.
- `.githooks/pre-commit` regenerates the vendor examples when a commit touches what they
  are generated from, so the pages land in the same commit as the change. Enable with
  `git config core.hooksPath .githooks`; CI remains the guarantee.
- `examples/generate.py --check` now prints a unified diff of what changed, so a red
  pipeline shows which behaviour moved without checking the branch out.
- Vendor example pages now cover **every hook each agent supports** (79 sections across 10
  agents), not one per agent: the payload, the normalized event, and what a decision
  produces there. Every page states what its claims rest on and tells adopters to verify
  against their own installation.
- `verified.basis` on every matrix row: a closed vocabulary (`live-run`, `vendor-source`,
  `vendor-docs`, `third-party-install`, `inherited`) saying what KIND of evidence a row
  rests on, queryable via `matrix.basis()`. Only Claude Code rests on a live run.
- `tools/capture.py`: record what an agent really sends and compare it against what the
  adapter claims, so a `vendor-docs` row can become a `live-run` one. The probe always
  allows, and payloads are reduced to shape before anything touches disk, so the capture
  file is safe to share. `tools/VERIFY.md` is the runbook.
- Junie CLI adapter: block, ask AND rewrite are all native on PreToolUse -- the only agent
  besides Claude Code needing no degradation at the gate.
- Tabnine CLI adapter: block on six of its eleven events, including AfterTool, which most
  agents treat as observation only.
- Replit's row moved from `inherited` to `vendor-docs`: its documentation was searched and
  no hook surface was found. Recorded as not-found rather than absent, since the search was
  of published docs and not of a running instance.
- Examples: cross-agent event log, cross-agent notifier.

### Added
- **The single-file bundler**, resolving the chock migration's GATING risk #3: a consumer
  vendoring a PreToolUse/SessionStart runner into an adopter repo needs a self-contained,
  stdlib-only file with no `import agentseam`, because that repo may never install this
  package at all. `bundler.bundle(agent) -> str` renders exactly that -- `contract.py` plus
  the named adapter, plus whatever it transitively needs (`gemini_cli` and `devin` both
  borrow `claude_code.looks_like_claude_code` for payload-envelope disambiguation;
  `codex_cli` and `vscode_copilot` need the shared `_windows.powershell_command` helper) --
  composed at the source level with `ast`, so a bundle can never drift from the adapter it
  was built from. Deterministic: the same `(agent, agentseam version)` always renders
  identical bytes, since every input is source text this package ships; the version is
  stamped in the header, as bytes, never a timestamp. The consumer hook point is a fenced
  `handle(event)` stub -- marker-delimited the same way `install.py`'s own block is -- that
  raises `NotImplementedError` until filled in, so an unmodified vendored file fails loudly
  rather than quietly behaving like an always-allow guard; everything around it (normalize
  stdin, degrade a decision to what this one agent can honor, speak its dialect) is
  agentseam's, following R1's scope discipline. Proven rather than asserted:
  `tests/test_bundler_subprocess.py` execs every supported agent's bundle as a real
  subprocess with agentseam **not importable** (`python -S`, which skips `site` entirely)
  against the same per-agent, per-event fixtures the adapter suite itself is built from,
  across four decision outcomes each, and asserts byte-identical output against the real
  installed adapter's own `dispatch.handle()`.
- **Opt-in content-comparison install identity.** `install()`/`installed()` tracked hook
  entry identity by marker presence alone, with unconditional overwrite-on-reinstall -- right
  for a single-command consumer, but wrong for one that independently toggles per-guard
  coverage claims (chock's `installed_pretooluse_policy_ids` is the motivating case, per a
  real historical bug documented in its own docstring: a stale hook whose guard changed kept
  reading as "enforced" because presence says "we wrote this," not "what we wrote still
  matches what we'd write today"). `installed()` now takes the same `events`/`command`/
  `matcher`/`fail_closed` arguments `install()` would use to render the fragment right now;
  passing them opts into comparing the INSTALLED bytes against the CURRENTLY-COMPILED ones,
  and a changed fragment reads as not-installed until `install()` re-syncs it. Omitting them
  keeps the exact default (marker-presence) behavior for every existing caller.
  `install.py` split into `install_config.py` (shared config I/O) and `install_identity.py`
  (the query) to stay under the file-size budget; the public surface is unchanged.
- **`ContentRule`: a deny on content matching a regex**, distinct from `Rule`'s tool-invocation
  model -- the shape chock's `scan-secrets` managed-setting fragment needs
  (`{"type": "file"|"text", "pattern": <regex>, "message": ...}`). `permissions.plan()` now
  accepts a mix of `Rule` and `ContentRule`, rendering and merging each on its own path. The
  honesty gate here produced a finding, not an assumption honored: verified directly against
  each vendor (2026-08-29) rather than taken on request, **no permission surface recorded in
  this project reads content** -- each matches a tool name, a command prefix, or a path glob.
  Claude Code looked like the one plausible candidate; a native content-pattern permission
  rule was requested there and closed **"not planned"** upstream
  (anthropics/claude-code#37509). The real mechanism for content-based denial on every agent
  here is a consumer-authored hook that inspects the payload itself (`agentseam.install`/
  `dispatch`) -- a different primitive, not a permissions rule. So every agent refuses every
  `ContentRule` today, each with its own evidenced reason rather than one blanket message;
  rendering into even the closest-looking vendor config would produce a fragment that reads
  like a content policy and enforces nothing, exactly the overclaim `plan()` exists to
  prevent. `render_content_rules()` returns `{}` unconditionally for now -- the mechanism
  (and the merge path in `plan()`) is real and ready for a per-vendor renderer once one is
  verified.

### Known limitations at this release
- **No agent has a real content-pattern permission renderer.** `ContentRule` is a real,
  useful primitive; every vendor recorded here refuses it today because none of their config
  surfaces read content bytes (see above). A consumer needing content-based denial today
  should use a hook (`agentseam.install`/`dispatch`), not `permissions.plan()`.

[0.3.5]: https://github.com/open-coder-ai/agentseam/compare/v0.3.4...v0.3.5
[0.3.4]: https://github.com/open-coder-ai/agentseam/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/open-coder-ai/agentseam/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/open-coder-ai/agentseam/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/open-coder-ai/agentseam/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/open-coder-ai/agentseam/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/open-coder-ai/agentseam/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/open-coder-ai/agentseam/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/open-coder-ai/agentseam/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/open-coder-ai/agentseam/releases/tag/v0.1.0
