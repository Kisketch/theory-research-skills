#!/usr/bin/env python3
"""Measured token use per research round: input, cache reads and writes, output, cache hit rate, and the share
spent by review subagents (blue team, red team, synthesizer, librarian). Read from the token counts in the
agent's own session records, never estimated.

Only numbers are read: token counts, timestamps, message ids and agent types. No message text, tool input or
output is copied into the project, printed, or passed to the agent. Agents MUST NOT open session record files
themselves; this script is the only reader.

    usage.py rounds                 # one line per round, then totals
    usage.py rounds --json FILE     # the same, as JSON (for the benchmark runner)
    usage.py sources                # which session record files were read, and what was skipped
    usage.py split [--since 2026-12-26]   # where the tokens went: research, review subagents, and fixing (the
                                    # main agent's work between a blue-team report with open issues and the
                                    # claim's next report or promotion)

Where the numbers come from: Claude Code writes every session to ~/.claude/projects/<project path with each
character that is not a letter or digit replaced by '-'>/<session>.jsonl, and subagent sessions to
<session>/subagents/*.jsonl. Each assistant message carries `usage` (input_tokens, cache_read_input_tokens,
cache_creation_input_tokens, output_tokens); one message can span several lines with the same message id, and is
counted once. A message is assigned to the round that was open at its timestamp (log/events.jsonl). A subagent
message is a review when its agent type (from its own record, or from the Task/Agent call that started it) is
one of REVIEW_AGENTS.

Other agents (Codex, Gemini CLI, Cursor) keep no such record in that place: this script then says "no usage
recorded" and prints no number. `--sessions DIR` reads another folder of JSONL files in the same format.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

REVIEW_AGENTS = {"blue-team", "red-team", "synthesizer", "librarian", "recheck"}
KINDS = ("input", "cache_read", "cache_write", "output")


def slug(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", str(path))


def default_dir(root: Path) -> Path:
    return Path.home() / ".claude" / "projects" / slug(root)


def ts(s) -> float | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def load(tdir: Path, root: Path):
    """Return (messages, task_windows, files_read). A message: dict(t, side, agent, usage...)."""
    files = sorted(tdir.rglob("*.jsonl")) if tdir.is_dir() else []
    msgs, seen, windows, starts, used = [], set(), [], {}, []
    for f in files:
        sub = "subagents" in f.parts
        n = 0
        for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                e = json.loads(ln)
            except ValueError:
                continue
            cwd = e.get("cwd")
            if cwd and not str(Path(cwd).resolve()).startswith(str(root)):
                continue
            m = e.get("message") if isinstance(e.get("message"), dict) else {}
            t = ts(e.get("timestamp"))
            # Task/Agent calls in the main session: the window in which a subagent of that type ran
            for c in m.get("content") or []:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use" and c.get("name") in ("Task", "Agent") and t is not None:
                    starts[c.get("id")] = (t, (c.get("input") or {}).get("subagent_type", "general"))
                if c.get("type") == "tool_result" and c.get("tool_use_id") in starts and t is not None:
                    t0, kind = starts.pop(c["tool_use_id"])
                    windows.append((t0, t, kind))
            u = m.get("usage")
            if e.get("type") != "assistant" or not isinstance(u, dict) or t is None:
                continue
            key = m.get("id") or e.get("requestId") or e.get("uuid")
            if key in seen:
                continue
            seen.add(key)
            n += 1
            msgs.append({"t": t, "side": bool(e.get("isSidechain") or sub),
                         "agent": e.get("agentType") or e.get("subagent_type") or e.get("subagentType"),
                         "input": int(u.get("input_tokens") or 0),
                         "cache_read": int(u.get("cache_read_input_tokens") or 0),
                         "cache_write": int(u.get("cache_creation_input_tokens") or 0),
                         "output": int(u.get("output_tokens") or 0)})
        used.append((f, n))
    for t0, kind in starts.values():              # a call still running: open window
        windows.append((t0, float("inf"), kind))
    return msgs, windows, used


def agent_of(msg, windows):
    if not msg["side"]:
        return "main"
    if msg["agent"]:
        return msg["agent"]
    kinds = {k for t0, t1, k in windows if t0 <= msg["t"] <= t1}
    if len(kinds) == 1:
        return kinds.pop()
    return "subagent (overlapping calls)" if kinds else "subagent (unknown)"


def rounds_of(root: Path):
    out = []
    for e in st.read(root / "log" / "events.jsonl"):
        if e["kind"] == "round_open":
            out.append({"id": e["id"], "t0": ts(e.get("ts")), "t1": None})
        elif e["kind"] == "round_close":
            for r in out:
                if r["id"] == e["id"]:
                    r["t1"] = ts(e.get("ts"))
    return out


def table(root: Path, tdir: Path):
    msgs, windows, used = load(tdir, root)
    rows = {}
    order = ["(before any round)"]
    rs = rounds_of(root)
    order += [r["id"] for r in rs] + ["(between rounds)"]
    for m in msgs:
        rid = "(before any round)" if rs and rs[0]["t0"] and m["t"] < rs[0]["t0"] else "(between rounds)"
        for r in rs:
            if r["t0"] and m["t"] >= r["t0"] and (r["t1"] is None or m["t"] <= r["t1"]):
                rid = r["id"]
        a = agent_of(m, windows)
        row = rows.setdefault(rid, {**{k: 0 for k in KINDS}, "review": 0, "messages": 0, "review_agents": {}})
        for k in KINDS:
            row[k] += m[k]
        row["messages"] += 1
        if a in REVIEW_AGENTS:
            tot = sum(m[k] for k in KINDS)
            row["review"] += tot
            row["review_agents"][a] = row["review_agents"].get(a, 0) + tot
    return [(r, rows[r]) for r in order if r in rows], used


def hit(row):
    denom = row["input"] + row["cache_read"] + row["cache_write"]
    return row["cache_read"] / denom if denom else None


def cmd_rounds(a, root):
    tdir = Path(a.transcripts) if a.transcripts else default_dir(root)
    rows, used = table(root, tdir)
    if not rows:
        print(f"no usage recorded: no assistant messages with token counts in {tdir}"
              + ("" if tdir.exists() else " (folder not found)")
              + ". This agent does not leave session records there, or the project was run elsewhere; no estimate is made.")
        if a.json:
            Path(a.json).write_text(json.dumps({"source": str(tdir), "rounds": [], "available": False}, indent=1))
        return 1
    total = {**{k: 0 for k in KINDS}, "review": 0, "messages": 0}
    def line(name, r):
        all_t = sum(r[k] for k in KINDS)
        h = hit(r)
        hs = f"{100 * h:4.0f}%" if h is not None else "    -"
        rs = f"{100 * r['review'] / all_t:6.0f}%" if all_t else "      -"
        print(f"{name:22s} {r['input']:9d} {r['cache_read']:10d} {r['cache_write']:9d} {r['output']:8d} {hs:>5s} {rs:>7s}")

    print(f"{'round':22s} {'input':>9s} {'cache rd':>10s} {'cache wr':>9s} {'output':>8s} {'hit':>5s} {'review':>7s}")
    for rid, r in rows:
        for k in total:
            total[k] += r[k]
        line(rid, r)
    line("total", total)
    print("hit = cache reads / all input tokens; review = share of all tokens spent by blue team, red team, "
          "synthesizer and librarian subagents")
    if a.json:
        Path(a.json).write_text(json.dumps({"source": str(tdir), "available": True, "total": total,
                                            "rounds": [{"round": rid, **r} for rid, r in rows]}, indent=1))
    return 0


FIX_CAP = 6 * 3600          # a fix window ends at the next report or promotion, at most six hours after the report


def fix_windows(root: Path):
    """[(t0, t1, claim)] from the ledger: after a blue-team report with open critical or major issues, until the
    claim's next blue-team report or promotion (or FIX_CAP)."""
    evs = st.read(root / "ledger" / "claims.jsonl")
    out = []
    for i, e in enumerate(evs):
        if e.get("kind") == "evidence" and e.get("ev_kind") == "blue-team" and \
                (e.get("open_critical") or e.get("open_major")):
            t0 = ts(e.get("ts"))
            if t0 is None:
                continue
            t1 = t0 + FIX_CAP
            for f in evs[i + 1:]:
                if f.get("id") == e["id"] and (f.get("kind") == "promote" or
                                               (f.get("kind") == "evidence" and f.get("ev_kind") == "blue-team")):
                    t1 = min(t1, ts(f.get("ts")) or t1)
                    break
            out.append((t0, t1, e["id"]))
    return out


def split(root: Path, tdir: Path, since: float = 0.0):
    """{'research', 'review', 'fixing', 'total'} tokens since a time, or None when there are no records."""
    msgs, windows, _ = load(tdir, root)
    if not msgs:
        return None
    fw = fix_windows(root)
    out = {"research": 0, "review": 0, "fixing": 0}
    for m in msgs:
        if m["t"] < since:
            continue
        n = sum(m[k] for k in KINDS)
        if agent_of(m, windows) in REVIEW_AGENTS:
            out["review"] += n
        elif not m["side"] and any(t0 <= m["t"] <= t1 for t0, t1, _ in fw):
            out["fixing"] += n
        else:
            out["research"] += n
    out["total"] = sum(out.values())
    return out


def cmd_split(a, root):
    tdir = Path(a.transcripts) if a.transcripts else default_dir(root)
    since = ts(a.since + "T00:00:00+00:00") if a.since else 0.0
    sp = split(root, tdir, since or 0.0)
    if not sp or not sp["total"]:
        print(f"no usage recorded in {tdir}; no estimate is made")
        return 1
    for k in ("research", "review", "fixing"):
        print(f"{k:9s} {sp[k]:12d} tokens  {100 * sp[k] / sp['total']:5.1f}%")
    print(f"{'total':9s} {sp['total']:12d} tokens" + (f" since {a.since}" if a.since else ""))
    print("review = blue team, red team, synthesizer, librarian, recheck subagents; fixing = the main agent between a "
          "blue-team report with open issues and the claim's next report or promotion; research = the rest")
    return 0


def cmd_sources(a, root):
    tdir = Path(a.transcripts) if a.transcripts else default_dir(root)
    _, _, used = load(tdir, root)
    print(f"session records: {tdir}" + ("" if tdir.exists() else " (not found)"))
    for f, n in used:
        print(f"  {f.relative_to(tdir) if tdir in f.parents else f}: {n} assistant message(s) with usage")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    ap.add_argument("--sessions", "--transcripts", dest="transcripts", help="folder of session JSONL files (default: Claude Code's for this project)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rounds"); r.add_argument("--json")
    sub.add_parser("sources")
    sp = sub.add_parser("split"); sp.add_argument("--since", help="YYYY-MM-DD (UTC)")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else st.find_root()
    return {"rounds": cmd_rounds, "sources": cmd_sources, "split": cmd_split}[a.cmd](a, root)


if __name__ == "__main__":
    sys.exit(main())
