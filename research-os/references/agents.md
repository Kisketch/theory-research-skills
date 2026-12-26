# research-os with any agent tool: one core, thin adapters

research-os is written for Claude Code, but nothing in it depends on one tool. A project has three layers:

1. **The core, which any agent can use.** The rules (`CLAUDE.md`, and `AGENTS.md`, which most tools read) and
   the tools in `tools/research-os/` (the log, the ledger, the goal contract, the write guard, the state card,
   the methodology). Everything is plain files and Python scripts run from a shell.
2. **One hook entry point.** `tools/research-os/hook.py` takes each tool's hook input, turns it into the one
   format the checks use, runs the check (`guard_writes.py`, `stop_gate.py`, `state.py start`) and answers in
   the tool's own format. A hook never blocks because of its own failure: outside a project, or when something
   breaks, it lets the step through.
3. **A thin adapter per tool.** Only config files: where that tool looks for hooks, subagents and rules. They are
   in `templates/adapters/<tool>/`, and the subagents are generated from `.claude/agents/*.md` so every tool's
   reviewers follow the same instructions.

## What each tool gets

`python <this skill>/scripts/rinit.py tools` prints this table from the code, so it stays current.

| Tool | Skill folder | Rules read | Write guard | Goal stop gate | State card | Subagents |
|---|---|---|---|---|---|---|
| Claude Code | `~/.claude/skills/` | CLAUDE.md | yes | yes | yes | `.claude/agents/*.md` |
| Codex | `~/.agents/skills/` | AGENTS.md | yes, after `/hooks` | yes, after `/hooks` | yes, after `/hooks` | `.codex/agents/*.toml` |
| GitHub Copilot CLI | `~/.agents/skills/` | AGENTS.md | yes (it reads `.claude/settings.json`) | yes | yes | not generated: reviews in a new session |
| Gemini CLI | `~/.agents/skills/` | GEMINI.md | yes | yes (AfterAgent) | yes | `.gemini/agents/*.md` |
| Cursor | `~/.agents/skills/` | a rule pointing to AGENTS.md | yes | yes (a follow-up message) | by rule | by rule: reviews in a new session |
| OpenCode | `~/.agents/skills/` | AGENTS.md | yes (plugin) | best effort (plugin) | by rule | `.opencode/agents/*.md` |
| Cline | `~/.cline/skills/` | a rule pointing to AGENTS.md | yes (macOS, Linux) | by rule | yes (TaskStart) | by rule: reviews in a new session |
| Any other (Windsurf, Aider, Zed, ...) | point it at `research-os/SKILL.md` | AGENTS.md | by rule, checked afterwards | by rule | by rule | by rule |

`~/.agents/skills/` is read by Codex, Gemini CLI, Cursor, OpenCode and Copilot CLI alike, so one copy of the
folder serves all five. Claude Code reads `~/.claude/skills/`, Cline `~/.cline/skills/`; a symbolic link to the
same folder works for both.

## Adding a tool to a project

```bash
python <this skill>/scripts/rinit.py new ~/research/x --title "..." --tool gemini --tool cursor
python <this skill>/scripts/rinit.py adapt ~/research/x --tool opencode      # an existing project
```

Claude Code, Codex and Copilot CLI need nothing: their files are in every project. `adapt` never overwrites:
a hook config that exists gets the missing research-os hooks merged in and keeps the user's own settings;
a file the user changed is left as it is with the new version beside it as `<file>.new`. `rinit.py upgrade`
refreshes the adapters a project has, and replaces an older research-os hook command instead of adding a second
one.

## When a tool cannot run a check: what takes its place

The rules never depend on a hook; a hook only makes a rule automatic. Where a tool lacks one:

- **No write guard:** the rules forbid editing `results/`, the log and the ledger by hand and deleting kept files;
  `state.py start` runs `keep.py check`, `ledger.py check` and `rlog.py check` at every session start, so a hand
  edit or a deleted Lean file is found at the latest in the next session. Nothing kept is lost: `keep.py` keeps
  hashes, and git keeps the files.
- **No stop gate:** the rule is to run `python tools/research-os/goal.py check-stop` before ending a turn and do
  what it prints. Cursor's and Cline's rule files repeat it.
- **No state card at session start:** the rule is to run `python tools/research-os/state.py start` first.
- **No subagents:** a red-team or blue-team review must still come from a fresh context. Start a new session (a
  new chat), give it only the claim id and tell it to follow `modules/blueteam/GUIDE.md` or
  `modules/redteam/GUIDE.md`; its report goes in `blueteam/` or `redteam/` like any other.
- **No hook on starting a subagent** (every tool but Claude Code): the review budget is not enforced when a
  review starts. The rule is to run `python tools/research-os/reviews.py check` before starting a blue-team or
  red-team review, or a new session for one, and to stop as it says when the budget is spent; `state.py`
  lists a spent budget under Blockers.
- **Windows without WSL:** the hook commands use a POSIX shell, and Cline's hook scripts have no PowerShell
  version yet. The rules apply as above.

## Notes per tool

- **Codex:** `references/codex.md` (setup, `/hooks`, the second opinion from another model family).
- **Copilot CLI:** reads Claude-format hooks from `.claude/settings.json`; the hook commands find the project
  without `$CLAUDE_PROJECT_DIR`. A shell command and Copilot's create tool are checked; for an `apply_patch` edit
  the file path may not reach the guard, which then lets it through and `state.py start` checks afterwards.
- **Gemini CLI:** `.gemini/settings.json` (BeforeTool, AfterAgent, SessionStart) and `.gemini/agents/*.md`.
  Gemini CLI asks before it runs a project hook it has not seen, and again when the command changes.
- **Cursor:** `.cursor/hooks.json` (beforeShellExecution, preToolUse, stop) and an always-applied rule. If Cursor
  is also set to load Claude Code's hooks, turn that off, or the checks run twice. If Cursor starts hooks outside
  the project folder they find no project and let everything through: try the check in §"Trying it".
- **OpenCode:** a plugin, `.opencode/plugins/research-os.js`, runs the guard before every tool call. On
  `session.idle` it sends the stop gate's reason back as a prompt through the SDK client; that call is not in the
  plugin documentation, so it is wrapped to fail quietly, and the written rule stays the real safeguard.
- **Cline:** `.clinerules/hooks/PreToolUse` and `TaskStart` (executable scripts, macOS and Linux), and
  `.clinerules/research-os.md`. Cline's TaskComplete hook cannot stop a task from finishing, so the stop gate is
  by rule.

## Adding another tool

1. Find where it reads rules, skills, hooks and subagents, and what JSON its hooks get and must answer.
2. Teach `scripts/hook.py` its input and output (a few lines in `normalize` and in the answer).
3. Put its config files in `templates/adapters/<tool>/`, each hook calling `hook.py <event> --tool <tool>`
   through the same shell line as the others (it finds the project and fails open).
4. If it has subagent files, add a target to `extras/maintainer/gen_agents.py`.
5. Add its row to `TOOLS` in `scripts/adapters.py` and its cases to `tests/research-os/test_adapters.py`.

## Trying it

In a test project (`rinit.py new /tmp/try --title test --tool <tool>`), start the tool in the folder, then:

1. A new session shows the state card (or the tool's rule makes the agent run `state.py start`).
2. Ask it to delete `formal/` or to edit `results/`: refused, with the reason.
3. Record a goal (`goal.py set ...`) and ask it to stop: it is sent back with the unmet criteria (where the
   table says yes).
4. Ask for a blue-team review: a subagent, or a new session where the table says so.
