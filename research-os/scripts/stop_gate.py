#!/usr/bin/env python3
"""Stop hook (Claude Code and Codex): do not end the turn before the user's goal is met.

Claude Code runs this when the agent tries to finish its turn. If `goal.py` says the goal is not met and
no valid pause is recorded, the hook prints {"decision": "block", "reason": ...}; Claude Code then keeps
the agent working and shows it the reason (the unmet criteria and what to do next).

It also sends the agent back while a kept file (a Lean source, a figure, a run, code; see keep.py) is missing or
a frozen one was changed since the last `keep.py snapshot`.

Runaway guards (policy.toml [goal]), for both reasons:
- if the agent tries to stop `max_idle_blocks` times in a row without logging any new work in between, the
  hook lets it stop and records a `goal_stall` event, so the next session, the red team and the human can see
  that it stopped without finishing and without a reason;
- in one session the hook sends the agent back at most `max_blocks_per_session` times in all, even while
  work keeps being logged; then it lets the agent stop and records `goal_session_cap`. The human starts the
  next session. Set it to 0 to let every stop through.

A pause with --reason safety-stop (a platform safety check or a denied permission stopped a step) always lets
the agent stop. The hook never asks the agent to retry, reword or route around such a stop.

Codex runs it too, from the project's .codex/hooks.json, once the human has trusted the hooks with
`/hooks`; Codex takes {"decision": "block", "reason": ...} the same way and continues with the reason as
its next prompt. Agents without hooks (Gemini CLI, Cursor, Codex before the hooks are trusted) follow the
same rule in CLAUDE.md / AGENTS.md: run `goal.py check-stop` before ending a turn and do what it prints.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def kept_files_message(root) -> str:
    try:
        import keep
        missing, changed, _ = keep.problems(root)
    except Exception:  # noqa: BLE001
        return ""
    if not (missing or changed):
        return ""
    how = (["`keep.py restore --missing` brings back what is gone"] if missing else []) + \
        (["for a frozen file you changed, copy the change to a new file and run `keep.py restore PATH`"] if changed else [])
    return ("kept files are missing or were changed since the last snapshot: " + ", ".join((missing + changed)[:6])
            + ". " + "; ".join(how) + ". Files leave the project only through `keep.py archive`, caches through "
            "`keep.py tidy`.")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".").resolve()
    if not os.environ.get("CLAUDE_PROJECT_DIR"):          # Codex: the session cwd may be a subfolder
        root = next((d for d in (root, *root.parents) if (d / "RESEARCH.md").exists()), root)
    if not (root / "RESEARCH.md").exists() or not (root / "log" / "events.jsonl").exists():
        return 0
    import _store as st
    import goal as g
    allowed, msg = g.stop_decision(root)
    goal_rec, recs, last = g.load(root)
    if not (recs and recs[-1]["kind"] == "goal_pause" and recs[-1].get("reason") == "safety-stop"):
        lost = kept_files_message(root)       # a session should not end with Lean files or runs gone
        if lost:
            allowed, msg = False, lost
    state_p = root / "log" / ".stopgate.json"
    if allowed:
        if state_p.exists():
            state_p.unlink()
        return 0
    gid = goal_rec["set"]["id"] if goal_rec else ""
    try:
        state = json.loads(state_p.read_text())
    except Exception:
        state = {}
    pol = g.policy(root)
    session = str(data.get("session_id") or "")
    blocks = state.get("blocks", 0) + 1 if state.get("session") == session else 1
    cap = int(pol.get("max_blocks_per_session", 20) or 0)
    if cap <= 0 or blocks > cap:
        st.append(g.log_path(root), {"kind": "goal_session_cap", "goal": gid,
                                     "detail": f"let the session stop after sending it back {blocks - 1} time(s) "
                                               f"(max_blocks_per_session = {cap})"})
        state_p.unlink(missing_ok=True)
        sys.stderr.write("research-os: this session reached its limit of automatic continuations; "
                         "the work is not finished. Start a new session to go on.\n")
        return 0
    idle = state.get("idle", 0) + 1 if state.get("last_seq") == last else 1
    limit = pol["max_idle_blocks"]
    if idle > limit:
        st.append(g.log_path(root), {"kind": "goal_stall", "goal": gid,
                                     "detail": f"stopped after {limit} refusals with no new work logged"
                                               + (": " + msg[:160] if msg.startswith("kept files") else "")})
        state_p.unlink(missing_ok=True)
        sys.stderr.write("research-os: stopping without finishing the goal; recorded as a stall.\n")
        return 0
    state_p.write_text(json.dumps({"last_seq": last, "idle": idle, "session": session, "blocks": blocks}))
    print(json.dumps({"decision": "block", "reason": msg}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
