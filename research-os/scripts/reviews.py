#!/usr/bin/env python3
"""Review budget: how much of the work since the last progress went to reviews, and whether another may start.

Reviews catch errors that a long context lets through, but a project that only reviews makes no progress. This
script counts the review sessions recorded since the last progress (a step closed, a goal criterion met, a claim
promoted, the human deciding to go on) and, where the agent leaves session records, the share of tokens the
review subagents used in that time (usage.py). When either is over its limit in policy.toml [review], no further
review starts: the hook refuses a blue-team or red-team subagent, and the agent writes a short report and stops
with `goal.py pause --reason review-budget --report FILE`.

    reviews.py status           # counts, share, limits, and what is disputed or deferred
    reviews.py check            # exit 0 if another review may start, 2 if the budget is spent (prints why)
    reviews.py hook             # PreToolUse hook for Task/Agent: refuses a blue-team or red-team subagent
                                # while the budget is spent (exit 2, reason on stderr); never blocks on its own error.
                                # The narrow `recheck` of a fix always runs: the ledger allows one per statement, and
                                # without it the review already paid for could not lead to a promotion

What counts as one review: one blue-team report (a bundle report recorded for several claims counts once), one
separate independent review, one red-team review of a bet, one red-team unlock review. A re-review after a fix
and a seeded-error trial add nothing.

Limits ([review]): max_reviews_between_progress (default 4), max_review_share (default 0.3: review subagents plus
the fixes they asked for, usage.py split, of all tokens since
the last progress, checked once at least min_tokens_for_share tokens were used; usage records needed). 0 turns a
limit off. A human resets the count with `goal.py resume --by human:<name> --decision ...`.
Standard library only.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

DEFAULTS = {"max_reviews_between_progress": 4, "max_review_share": 0.3, "min_tokens_for_share": 2_000_000}
PROGRESS_LOG = ("step_close", "goal_meet", "goal_set", "goal_resume", "goal_done")
PROGRESS_LEDGER = ("promote", "refute")
REVIEW_AGENTS = ("blue-team", "red-team")


def find_root(start: Path) -> Path | None:
    for d in (start, *start.parents):
        if (d / "RESEARCH.md").exists():
            return d
    return None


def policy(root: Path) -> dict:
    try:
        import tomllib
        got = tomllib.loads((root / "policy.toml").read_text(encoding="utf-8")).get("review", {})
    except Exception:
        got = {}
    return {**DEFAULTS, **{k: v for k, v in got.items() if k in DEFAULTS}}


def _t(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0.0


def since_progress(root: Path) -> dict:
    """When the last progress was: its time, and per store the last progress record's time and seq. Records keep
    whole seconds, so within one store the seq orders them; a record of the other store in the same second as
    the progress is taken to be before it."""
    out = {"t": 0.0, "log": (0.0, 0), "ledger": (0.0, 0)}
    for store, path, kinds in (("log", root / "log" / "events.jsonl", PROGRESS_LOG),
                               ("ledger", root / "ledger" / "claims.jsonl", PROGRESS_LEDGER)):
        for e in st.read(path):
            if e.get("kind") in kinds:
                out[store] = (_t(e.get("ts")), e.get("seq", 0))
        out["t"] = max(out["t"], out[store][0])
    return out


def _after(e, since, store):
    t, (ts_, seq) = _t(e.get("ts")), since[store]
    if e.get("seq", 0) <= seq:
        return False
    return t > since["t"] or (t == since["t"] and ts_ == since["t"])


def reviews_since(root: Path, since: dict) -> list[str]:
    """One line per review session recorded after the last progress."""
    out, seen = [], set()
    led = st.read(root / "ledger" / "claims.jsonl")
    for e in led:
        if not _after(e, since, "ledger"):
            continue
        if e.get("kind") == "evidence" and e.get("ev_kind") in ("blue-team", "independent-review"):
            if "same fresh-context session" in (e.get("note") or ""):
                continue                                   # --also: the blue-team session counted already
            if e["ev_kind"] == "blue-team" and e.get("recheck") and any(
                    x.get("kind") == "evidence" and x.get("id") == e.get("id") and x.get("shash") == e.get("shash")
                    and x["seq"] < e["seq"] and (x.get("open_critical") or x.get("open_major")) for x in led):
                continue                                   # the re-review of a fix: bounded by max_fix_rounds
            art = ",".join(a["path"] for a in e.get("artifacts") or []) or f"#{e.get('seq')}"
            key = (e["ev_kind"], art)
            if key in seen:
                continue                                   # one bundle report, recorded for several claims
            seen.add(key)
            out.append(f"{e['ev_kind']} {art}")
        elif e.get("kind") == "unlock":
            out.append(f"red-team unlock {e.get('review')}")
    for e in st.read(root / "log" / "events.jsonl"):
        if _after(e, since, "log") and e.get("kind") == "bet_review":
            out.append(f"red-team on bet {e.get('bet')}")
    return out


def share_since(root: Path, t0: float):
    """(review + fixing tokens, all tokens) since t0 from the session records, or None when there are none.
    Fixing is the main agent's work after a blue-team report with open issues (usage.py split)."""
    try:
        import usage
        sp = usage.split(root, usage.default_dir(root), t0)
    except Exception:
        return None
    return (sp["review"] + sp["fixing"], sp["total"]) if sp and sp["total"] else None


def budget(root: Path, with_usage: bool = True) -> dict:
    pol = policy(root)
    since = since_progress(root)
    revs = reviews_since(root, since)
    sh = share_since(root, since["t"]) if with_usage else None
    why = []
    cap = int(pol["max_reviews_between_progress"] or 0)
    if cap and len(revs) >= cap:
        why.append(f"{len(revs)} review sessions since the last progress (max_reviews_between_progress = {cap})")
    lim = float(pol["max_review_share"] or 0)
    if lim and sh and sh[1] >= int(pol["min_tokens_for_share"]) and sh[0] / sh[1] > lim:
        why.append(f"reviews and the fixes they asked for used {100 * sh[0] / sh[1]:.0f}% of the {sh[1]:,} tokens "
                   "since the last progress "
                   f"(max_review_share = {lim:.0%})")
    return {"reviews": revs, "cap": cap, "share": sh, "share_cap": lim, "over": bool(why), "why": why, "since": since}


STOP = ("Stop reviewing. Write plan/review-status-<date>.md in plain words: what was reviewed, what the reviews "
        "found that affects correctness, what is still open or disputed, and what you would do next. Then record "
        "`goal.py pause --reason review-budget --report <that file>` and tell the human. Reviews start again after "
        "progress (a step closed, a claim promoted) or `goal.py resume --by human:<name> --decision ...`.")


def cmd_status(a, root):
    b = budget(root)
    cap = b["cap"] or "no limit"
    print(f"reviews since the last progress: {len(b['reviews'])} (limit {cap})")
    for r in b["reviews"]:
        print(f"  {r}")
    if b["share"]:
        rv, tot = b["share"]
        print(f"review share of tokens since the last progress: {100 * rv / tot:.0f}% of {tot:,} "
              f"(limit {b['share_cap']:.0%})" if b["share_cap"] else f"review share: {100 * rv / tot:.0f}% (no limit)")
    else:
        print("review share of tokens: no session records (this agent keeps none there); only the count applies")
    try:
        import ledger
        C = ledger.claims(root)
        for d in ledger.open_disputes(root, C):
            print(f"disputed: {d}")
    except SystemExit:
        pass
    if b["over"]:
        print("REVIEW BUDGET SPENT: " + "; ".join(b["why"]))
        print(STOP)
        return 2
    return 0


def cmd_check(a, root):
    b = budget(root, with_usage=not a.no_usage)
    if b["over"]:
        print("review budget spent: " + "; ".join(b["why"]) + ". " + STOP)
        return 2
    print(f"ok: {len(b['reviews'])} review(s) since the last progress")
    return 0


def refusal(root: Path, tool_input: dict) -> str:
    """Why this subagent may not start now, or "". Used by the hook here and by guard_writes.py (other tools)."""
    kind = str(tool_input.get("subagent_type") or tool_input.get("agent_type") or "")
    if kind not in REVIEW_AGENTS:
        return ""
    b = budget(root)
    return "review budget spent: " + "; ".join(b["why"]) + ". " + STOP if b["over"] else ""


def cmd_hook(a, root_unused):
    import json
    import os
    try:
        data = json.load(sys.stdin)
        ti = data.get("tool_input") or {}
        if data.get("tool_name") not in ("Task", "Agent"):
            return 0
        start = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".").resolve()
        root = find_root(start)
        if root is None:
            return 0
        why = refusal(root, ti)
    except Exception as ex:  # noqa: BLE001  a broken hook never locks the agent out
        print(f"reviews hook: skipped ({ex})", file=sys.stderr)
        return 0
    if why:
        print(why, file=sys.stderr)
        return 2
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    c = sub.add_parser("check")
    c.add_argument("--no-usage", action="store_true", help="count review sessions only; do not read session records")
    sub.add_parser("hook")
    a = ap.parse_args(argv)
    if a.cmd == "hook":
        return cmd_hook(a, None)
    root = Path(a.root).resolve() if a.root else find_root(Path.cwd().resolve())
    if root is None:
        sys.exit("reviews: run it inside a research-os project (no RESEARCH.md found)")
    return {"status": cmd_status, "check": cmd_check}[a.cmd](a, root)


if __name__ == "__main__":
    sys.exit(main())
