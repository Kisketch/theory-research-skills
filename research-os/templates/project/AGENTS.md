# Rules for agents in this project

The rules are in `CLAUDE.md`. They apply to every agent (Codex, Gemini CLI, Cursor, Claude Code and any other). Read
it in full at the start of every session and follow it. The four most often broken, in one line each:

1. The user's goal is the only finish line: before you end a turn, `python tools/research-os/goal.py check-stop`
   must exit 0; if it exits 2, do what it prints. A platform safety check or a denied permission is always a valid
   stop: record `goal.py pause --reason safety-stop`, tell the human, and do not retry, reword or redo the step.
2. Look before you work: before a step's first round, search what is known and record it (`survey.py step`).
3. Nothing the project made is deleted: caches go with `keep.py tidy`, files in the way with `keep.py archive`. Never
   run `git clean`, `git reset --hard` or `rm` on project files. Derivations go to their own file first (`keep.py draft`).
4. The Lean version comes from `lean_audit.py toolchain` (the newest stable release), never from memory.

Where a hook does not run, the rules still hold and are yours to follow: run `python tools/research-os/state.py start`
at the start of a session, `goal.py check-stop` before you end a turn, `reviews.py check` before you start a review,
and never write `results/`, the log, the ledger or `STATE.md` by hand. A red-team or blue-team review always comes
from a fresh context: a subagent, or, without subagents, a new session the human starts with the claim id.

## Codex

- The skill is `$research-os`; its folder is written in `tools/research-os/SKILL_PATH`. Where `CLAUDE.md` names a
  module or reference, read it from there.
- The hooks in `.codex/hooks.json` run only after the human trusts them with `/hooks`. If no state card was printed at
  the start of this session they are not trusted yet: say so once, and follow the paragraph above.
- The subagents are in `.codex/agents/` (reader, librarian, red-team, blue-team, recheck, synthesizer). Spawn them by
  name where `CLAUDE.md` says to use a subagent.

Other tools (Gemini CLI, Cursor, Copilot CLI, OpenCode, Cline): `references/agents.md` in the skill folder.
