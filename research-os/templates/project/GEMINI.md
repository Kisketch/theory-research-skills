# Rules for Gemini CLI in this project

This project's rules are in `CLAUDE.md`. They apply to every agent (Codex, Gemini CLI, Cursor, Claude Code
and any other), not only to Claude. Read it in full at the start of every session and follow it.

The most often broken rule, repeated here: the user's goal (`tools/research-os/goal.py status`) is the only
finish line. Finishing a sub-step, such as restating or formalizing the problem, writing a plan, proving
one lemma or drafting one section, is not a reason to stop or to ask whether to continue. Before you end
a turn, run `python tools/research-os/goal.py check-stop`. If it exits with code 2, do not end the turn:
do what it prints. Stop only when it exits 0.
