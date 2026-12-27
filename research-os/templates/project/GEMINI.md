# Rules for Gemini CLI in this project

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

The second, repeated too: never delete project files. Lean files and everything in `formal/` except
`formal/.lake/`, figures, simulation runs, code, evidence, the paper, scratch drafts and notes are kept, not
caches. Clear caches with `python tools/research-os/keep.py tidy`; move a file out of the way with
`python tools/research-os/keep.py archive PATH --why "..."`. Never run `git clean`, `git reset --hard` or
`rm` on them. `python tools/research-os/keep.py check` must pass before you end a session. A lost or emptied
file comes back with `keep.py restore`. Write each case split or derivation to `derivations/` first (`keep.py
draft`), never replace a file with a summary of it, and copy what worked in a round with `keep.py salvage`.
Before formal work, take the Lean version from `python tools/research-os/lean_audit.py toolchain` (the newest
stable release Mathlib has a release for), never from memory, and never a release candidate or nightly.
