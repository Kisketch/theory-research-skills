#!/usr/bin/env python3
"""Claude Code Stop hook: do not end the turn before the user's goal is met.

Claude Code runs this when the agent tries to finish its turn. If `goal.py` says the goal is not met and
no valid pause is recorded, the hook prints {"decision": "block", "reason": ...}; Claude Code then keeps
the agent working and shows it the reason (the unmet criteria and what to do next).

Before that, it blocks while a kept file (a Lean source, a figure, a run, code; see keep.py) is missing or a
frozen one was changed since the last `keep.py snapshot`.

Runaway guard: if the agent tries to stop `max_idle_blocks` times in a row (policy.toml [goal]) without
logging any new work in between, the hook lets it stop, and records a `goal_stall` event so the next
session, the red team and the human can see that it stopped without finishing and without a reason.

Other agents (Codex, Gemini CLI, ...) do not run this hook; for them the same rule is in CLAUDE.md /
AGENTS.md: run `goal.py check-stop` before ending a turn and do what it prints.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".").resolve()
    if not (root / "RESEARCH.md").exists() or not (root / "log" / "events.jsonl").exists():
        return 0
    import _store as st
    import goal as g
    try:                                  # kept files first: a session must not end with Lean files or runs gone
        import keep
        missing, changed, _ = keep.problems(root)
        if missing or changed:
            lost = ", ".join((missing + changed)[:6])
            print(json.dumps({"decision": "block", "reason":
                              f"kept files are missing or were changed since the last snapshot: {lost}. Restore them "
                              "(git checkout, the archive) before ending; `keep.py check` lists them. Files leave the "
                              "project only through `keep.py archive`; caches through `keep.py tidy`."}))
            return 0
    except Exception:  # noqa: BLE001
        pass
    allowed, msg = g.stop_decision(root)
    state_p = root / "log" / ".stopgate.json"
    if allowed:
        if state_p.exists():
            state_p.unlink()
        return 0
    _, _, last = g.load(root)
    try:
        state = json.loads(state_p.read_text())
    except Exception:
        state = {}
    idle = state.get("idle", 0) + 1 if state.get("last_seq") == last else 1
    limit = g.policy(root)["max_idle_blocks"]
    if idle > limit:
        goal_rec, _, _ = g.load(root)
        st.append(g.log_path(root), {"kind": "goal_stall", "goal": goal_rec["set"]["id"],
                                     "detail": f"stopped after {limit} refusals with no new work logged"})
        state_p.unlink(missing_ok=True)
        sys.stderr.write("research-os: stopping without finishing the goal; recorded as a stall.\n")
        return 0
    state_p.write_text(json.dumps({"last_seq": last, "idle": idle}))
    print(json.dumps({"decision": "block", "reason": msg}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
