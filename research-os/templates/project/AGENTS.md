# Rules for agents in this project

This project's rules are in `CLAUDE.md`. They apply to every agent (Codex, Gemini CLI, Cursor, Claude Code
and any other), not only to Claude. Read it in full at the start of every session and follow it.

The most often broken rule, repeated here: the user's goal (`tools/research-os/goal.py status`) is the only
finish line. Finishing a sub-step, such as restating or formalizing the problem, writing a plan, proving
one lemma or drafting one section, is not a reason to stop or to ask whether to continue. Before you end
a turn, run `python tools/research-os/goal.py check-stop`. If it exits with code 2, do not end the turn:
do what it prints. Stop only when it exits 0. A step stopped by a platform safety check or a denied permission is
always a valid stop: record `goal.py pause --reason safety-stop`, tell the human, and do not retry, reword,
move it to another model or redo it yourself. Never try variants without a reason: say why the last
attempt failed and why the next one avoids that cause; after many rounds with no step closed, write a plain
status report and let the human decide (`goal.py pause --reason step-back`). Ask agents for research records (what was tried, the result,
the evidence, the cause of failure), never for their thinking, a context dump or a session transcript.
The second most often broken: working before looking. Before a step's first round, search what is already known
and record it (`survey.py step`); take over known results and methods first; an unrefereed, unchecked preprint is
a lead, not a basis.

The second, repeated too: never delete project files. Lean files and everything in `formal/` except
`formal/.lake/`, figures, simulation runs, code, evidence, the paper, scratch drafts and notes are kept, not
caches. Clear caches with `python tools/research-os/keep.py tidy`; move a file out of the way with
`python tools/research-os/keep.py archive PATH --why "..."`. Never run `git clean`, `git reset --hard` or
`rm` on them. `python tools/research-os/keep.py check` must pass before you end a session. A lost or emptied
file comes back with `keep.py restore`. Write each case split or derivation to `derivations/` first (`keep.py
draft`), never replace a file with a summary of it, and copy what worked in a round with `keep.py salvage`.
Before formal work, take the Lean version from `python tools/research-os/lean_audit.py toolchain` (the newest
stable release Mathlib has a release for), never from memory, and never a release candidate or nightly.

## Codex

- The research-os skill is `$research-os` (installed in `~/.agents/skills/research-os` or the project's
  `.agents/skills/research-os`); its folder is also written in `tools/research-os/SKILL_PATH`. Where `CLAUDE.md`
  names a module or reference, read it from that folder.
- The hooks in `.codex/hooks.json` are the same as Claude's: the write guard, the stop gate and the session start.
  Codex runs them only after the human trusts them with `/hooks`. If `state.py start` did not print a state card
  at the start of this session, the hooks are not trusted yet: run `python tools/research-os/state.py start`
  yourself, run `goal.py check-stop` before every end of turn, and tell the human once that the hooks wait for `/hooks`.
- The subagents are in `.codex/agents/` (reader, librarian, red-team, blue-team, synthesizer). Spawn them by name
  where `CLAUDE.md` says to use a subagent; a review by the red or blue team always runs in a fresh subagent,
  never in this session.
- A second opinion from another model family (`tools/research-os/cross_review.py`) is an extra review, run only
  when the human asked for it or `policy.toml [cross_review]` turns it on. It sends the files it names to that
  model's provider.

## Any other agent tool (Gemini CLI, Cursor, Copilot CLI, OpenCode, Cline, ...)

- Hooks make three rules automatic where the tool supports them (`references/agents.md` in the research-os skill
  lists which). Where they do not run, the rules still hold and are yours to follow: run
  `python tools/research-os/state.py start` at the start of a session, `python tools/research-os/goal.py check-stop`
  before you end a turn, and never write `results/`, the log, the ledger or `STATE.md` by hand.
- A red-team or blue-team review always comes from a fresh context. Without subagents, the human starts a new
  session for it: say so, and give the claim id it should review.
