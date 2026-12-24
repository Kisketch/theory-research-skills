# research-os

This is a research-os project. Its rules are in `AGENTS.md` and `CLAUDE.md` in the project root; they apply to
every agent. Read both at the start of a task and follow them. The research-os skill folder is the path in
`tools/research-os/SKILL_PATH`. Run `python tools/research-os/state.py start` first if no state card was shown,
and `python tools/research-os/goal.py check-stop` before you say the task is complete: Cline cannot be stopped
from finishing by a hook, so this check is yours to run.
