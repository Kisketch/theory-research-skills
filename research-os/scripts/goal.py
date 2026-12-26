#!/usr/bin/env python3
"""Goal contract: the user's goal is the only finish line.

Some models split a task into small parts, finish one part (for example, writing the problem down
formally), report, and wait to be told to continue. This script records what the user actually asked
for and how to tell when it is done, and refuses to let the agent call the work finished, or stop,
before then. A finished sub-step is never a reason to stop.

    goal.py set --goal "the user's request, in their words" --source "where they said it" \
            --done-when "file:paper/main.pdf" --done-when "claim:C004 OR claim:C004=refuted" \
            [--done-when "cmd:python code/check.py"] [--done-when "judge:what a person would accept"] \
            [--by human:<name>]            (a second goal, or a change, needs --by human:<name>)
    goal.py meet K3 --evidence "path or claim id, and why it shows K3 holds"   (judge criteria only)
    goal.py pause --reason needs-human|blocked|budget|external-wait|session-limit|safety-stop --detail "..." \
            [--question "the one question for the human, with your recommended answer"] \
            [--tried "what you tried"] [--unblock "what would unblock it"] [--request-id ID]
            (safety-stop: a platform safety check or a denied permission stopped a step. Always valid; the
             step is not retried, reworded, moved to another model or taken over: the human decides.)
    goal.py pause --reason step-back --detail "..." --report plan/status-YYYY-MM-DD.md
            (after max_rounds_without_progress closed rounds with no step closed and no criterion met: a plain
             report of what is proved, what is missing, whether the current strategy can finish and at what
             cost; the human decides)
    goal.py pause --reason review-budget --detail "..." --report plan/review-status-YYYY-MM-DD.md
            (only while `reviews.py check` says the review budget is spent: what was reviewed, what affects
             correctness, what is open or disputed; the human decides)
    goal.py resume --by human:<name> --decision "go on with ..., or change course to ..."   (the human only)
    goal.py done --summary "what was delivered"   (refused while any criterion fails)
    goal.py status           # the goal, each criterion PASS/FAIL, the last pause
    goal.py next             # what to do now: the first unmet criterion and the log's last "next"
    goal.py check-stop       # exit 0: stopping is allowed now; exit 2: it is not (prints why and what to do)
    goal.py check            # the log's hash chain and the goal records are consistent

Criteria (`--done-when`), each checked from the files, not from what the agent says:
    file:<path>               the file exists and is not empty
    claim:<id>[=status]       the ledger claim has that status (default verified; also refuted, retracted)
    cmd:<command>             the command exits 0 when run from the project root
    judge:<text> (or no prefix) a judgement; it counts only after `meet` with evidence naming an existing
                              file or a ledger claim
    "A OR B"                  either alternative (for example: prove it, or find a counterexample)

The Claude Code Stop hook `stop_gate.py` runs `check-stop` every time the agent tries to end its turn and
sends it back to work when the answer is no. Source of truth: log/events.jsonl. Rules: policy.toml [goal].
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

REASONS = ("needs-human", "blocked", "budget", "external-wait", "session-limit", "safety-stop", "step-back",
           "review-budget")
DEFAULTS = {"cmd_timeout": 600, "min_failed_attempts_for_blocked": 2, "max_idle_blocks": 3,
            "max_blocks_per_session": 20, "max_rounds_without_progress": 8}
# Words that describe a step on the way, not an end state. A criterion made only of these is a warning sign.
INTERMEDIATE = re.compile(r"\b(formali[sz](e|ed|ation)|restate|outline|plan|framework|set ?up|sketch|"
                          r"understand|survey|literature|notation|define|definitions?|approach|strategy|"
                          r"first step|preliminar(y|ies)|scaffold|skeleton)\b", re.I)
PROGRESS_KINDS = {"round_open", "round_close", "attempt", "step_open", "step_close", "lesson", "correct",
                  "bet_open", "bet_review", "bet_response", "bet_close", "goal_meet", "goal_set"}


def die(msg, code=1):
    print(f"goal: {msg}", file=sys.stderr)
    sys.exit(code)


def log_path(root):
    return root / "log" / "events.jsonl"


ADVANCE_KINDS = ("step_close", "goal_meet", "goal_set", "goal_resume", "goal_done")


def rounds_without_progress(recs):
    """Closed rounds since a step was closed, a criterion was met, or the human last decided to go on."""
    n = 0
    for e in recs:
        if e["kind"] in ADVANCE_KINDS:
            n = 0
        elif e["kind"] == "round_close":
            n += 1
    return n


def stepped_back(recs):
    """True if a step-back pause was recorded after the last progress event."""
    for e in reversed(recs):
        if e["kind"] in ADVANCE_KINDS:
            return False
        if e["kind"] == "goal_pause" and e.get("reason") == "step-back":
            return True
    return False


def progress_gate(root):
    """(allowed, message) for opening another round: refused after too many rounds without progress."""
    recs = st.read(log_path(root))
    cap = int(policy(root).get("max_rounds_without_progress", 8) or 0)
    n = rounds_without_progress(recs)
    if not cap or n < cap:
        return True, ""
    return False, (f"{n} rounds closed since the last step was closed or a criterion was met "
                   f"(max_rounds_without_progress = {cap}). Step back instead of trying another variant: write "
                   "plan/status-<date>.md in plain words (what is proved, what is missing, why each remaining part "
                   "is hard, whether the current strategy can finish and roughly what it would cost), record "
                   "`goal.py pause --reason step-back --report <that file>` and ask the human. Rounds open again "
                   "after `goal.py resume --by human:<name> --decision ...`")


def policy(root):
    try:
        import tomllib
        got = tomllib.loads((root / "policy.toml").read_text(encoding="utf-8")).get("goal", {})
    except Exception:
        got = {}
    return {**DEFAULTS, **got}


def parse_criterion(text, k):
    text = text.strip()
    alts = []
    for part in re.split(r"\s+OR\s+", text):
        m = re.match(r"^(file|claim|cmd|judge):\s*(.+)$", part.strip(), re.S)
        kind, spec = (m.group(1), m.group(2).strip()) if m else ("judge", part.strip())
        if kind == "claim" and not re.match(r"^[A-Za-z]+\d+(=(verified|refuted|retracted))?$", spec):
            die(f"{k}: claim criterion must look like claim:C004 or claim:C004=refuted, got {spec!r}")
        if not spec:
            die(f"{k}: empty criterion")
        alts.append({"kind": kind, "spec": spec})
    if any(a["kind"] == "judge" for a in alts) and len(alts) > 1:
        die(f"{k}: a judge criterion cannot be one side of OR; split it or make both sides checkable")
    return {"k": k, "text": text, "alts": alts}


def load(root):
    """Replay the log. Returns (goal or None, every record, last seq)."""
    recs = st.read(log_path(root))
    goal = None
    for e in recs:
        kind = e["kind"]
        if kind == "goal_set":
            goal = {"set": e, "criteria": e["criteria"], "met": {}, "pauses": [], "done": None,
                    "stalls": []}
        elif goal is None:
            continue
        elif kind == "goal_meet":
            goal["met"][e["k"]] = e
        elif kind == "goal_pause":
            goal["pauses"].append(e)
        elif kind == "goal_stall":
            goal["stalls"].append(e)
        elif kind == "goal_session_cap":
            goal.setdefault("caps", []).append(e)
        elif kind == "goal_done":
            goal["done"] = e
    return goal, recs, (recs[-1]["seq"] if recs else 0)


def claim_status(root, cid):
    try:
        import ledger
    except Exception:
        return None
    try:
        c = ledger.claims(root).get(cid)
    except SystemExit:
        return None
    return c["status"] if c else None


def claim_weakened(root, cid):
    try:
        import ledger
        c = ledger.claims(root).get(cid)
        return ledger.weakened(c) if c else []
    except (Exception, SystemExit):  # noqa: BLE001
        return []


def lock_goal_claims(root, crit):
    """Lock every existing claim a criterion names: the goal fixes the statement before any proof."""
    try:
        import ledger
        C = ledger.claims(root)
    except (Exception, SystemExit):  # noqa: BLE001
        return []
    done = []
    for c in crit:
        for a in c["alts"]:
            if a["kind"] == "claim":
                cid = a["spec"].partition("=")[0]
                if cid in C and not C[cid]["locked"]:
                    st.append(ledger.lpath(root), {"kind": "lock", "id": cid, "shash": C[cid]["shash"],
                                                   "statement": C[cid]["statement"], "why": "named by the goal"})
                    C[cid]["locked"] = True
                    done.append(cid)
    return done


def _evidence_ok(root, text):
    if re.search(r"\b[A-Z]{1,3}\d{2,}\b", text) and any(
            claim_status(root, m) for m in re.findall(r"\b[A-Z]{1,3}\d{2,}\b", text)):
        return True
    for tok in re.findall(r"[\w./-]+", text):
        if "/" in tok or "." in tok:
            p = (root / tok)
            if p.exists() and (p.is_dir() or p.stat().st_size > 0):
                return True
    return False


def evaluate(root, goal, run_cmds=True):
    """One (ok, detail) per criterion."""
    pol, out = policy(root), []
    for c in goal["criteria"]:
        oks, details = [], []
        for a in c["alts"]:
            kind, spec = a["kind"], a["spec"]
            if kind == "file":
                p = root / spec
                ok = p.exists() and (p.is_dir() and any(p.iterdir()) or p.is_file() and p.stat().st_size > 0)
                details.append(f"{spec} {'exists' if ok else 'missing or empty'}")
            elif kind == "claim":
                cid, _, want = spec.partition("=")
                want = want or "verified"
                got = claim_status(root, cid)
                ok = got == want
                weak = claim_weakened(root, cid) if ok and want == "verified" else []
                if weak:
                    ok = False
                    details.append(f"{cid} is verified, but only after its locked statement was weakened "
                                   f"({weak[0]['review']}): the goal asked for the original statement")
                else:
                    details.append(f"{cid} is {got or 'not in the ledger'} (need {want})")
            elif kind == "cmd":
                if not run_cmds:
                    ok, d = False, "not run"
                else:
                    try:
                        r = subprocess.run(spec, shell=True, cwd=root, capture_output=True, text=True,
                                           timeout=pol["cmd_timeout"])
                        ok = r.returncode == 0
                        tail = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
                        d = f"exit {r.returncode}" + (f": {tail[0][:120]}" if tail[0] else "")
                    except subprocess.TimeoutExpired:
                        ok, d = False, f"timed out after {pol['cmd_timeout']} s"
                details.append(f"`{spec}` {d}")
            else:
                m = goal["met"].get(c["k"])
                ok = bool(m)
                details.append(f"met: {m['evidence']}" if m else "not yet shown (goal.py meet)")
            oks.append(ok)
        out.append((any(oks), "; ".join(details)))
    return out


def require_goal(root):
    goal, recs, last = load(root)
    if goal is None:
        die("no goal recorded. Record the user's request first: goal.py set --goal ... --done-when ...")
    return goal, recs, last


def lint(criteria):
    warns = []
    checkable = [c for c in criteria if any(a["kind"] != "judge" for a in c["alts"])]
    if not checkable:
        warns.append("every criterion is a judgement; add at least one that a file, a claim or a command "
                     "can show (file:..., claim:..., cmd:...)")
    for c in criteria:
        if INTERMEDIATE.search(c["text"]):
            warns.append(f"{c['k']} ({c['text']!r}) reads like a step on the way, not the end state the user "
                         "asked for. Done means the user's goal is met, not that a stage of the work is.")
    return warns


def cmd_set(a, root):
    goal, recs, _ = load(root)
    if goal and not goal["done"] and not (a.by or "").startswith("human:"):
        die(f"a goal is already open ({goal['set']['id']}). Changing it needs --by human:<name> and the "
            "human's words in --source: a goal is never narrowed by the agent.")
    if not a.done_when:
        die("give at least one --done-when")
    if not a.source:
        die("--source: where the user said this (for example 'user message 2026-12-19 06:08')")
    n = 1 + sum(1 for e in recs if e["kind"] == "goal_set")
    gid = f"G{n}"
    crit = [parse_criterion(t, f"K{i}") for i, t in enumerate(a.done_when, 1)]
    for w in lint(crit):
        print(f"WARNING {w}")
    st.append(log_path(root), {"kind": "goal_set", "id": gid, "goal": a.goal, "source": a.source,
                               "criteria": crit, "by": a.by or "agent",
                               "supersedes": goal["set"]["id"] if goal and not goal["done"] else None})
    locked = lock_goal_claims(root, crit)
    if locked:
        print(f"locked the statements of {', '.join(locked)}: the goal is about them as they read now")
    print(f"{gid} recorded with {len(crit)} criteria. Work until `goal.py done` succeeds; finishing a "
          "sub-step is not a reason to stop.")


def cmd_meet(a, root):
    goal, _, _ = require_goal(root)
    c = next((c for c in goal["criteria"] if c["k"] == a.k), None)
    if c is None:
        die(f"no criterion {a.k}")
    if c["alts"][0]["kind"] != "judge":
        die(f"{a.k} is checked from the files ({c['text']}); `meet` is only for judge criteria")
    if not _evidence_ok(root, a.evidence):
        die("the evidence must name an existing, non-empty file in the project or a ledger claim id")
    st.append(log_path(root), {"kind": "goal_meet", "goal": goal["set"]["id"], "k": a.k,
                               "evidence": a.evidence})
    print(f"{a.k} met.")


def _failed_attempts_since(recs, seq):
    return [e for e in recs if e["kind"] == "attempt" and e["seq"] > seq and e.get("result") in
            ("failed", "partial", "inconclusive", "abandoned")]


def cmd_pause(a, root):
    goal, recs, _ = require_goal(root)
    pol = policy(root)
    if goal["done"]:
        die("the goal is already done")
    if a.reason == "step-back":
        rp = root / (a.report or "")
        if not a.report or not rp.is_file() or len(rp.read_text(encoding="utf-8", errors="replace").split()) < 80:
            die("step-back: give --report, a plain status report in the project of at least 80 words (what is "
                "proved, what is missing, why the rest is hard, whether the strategy can finish)")
    if a.reason == "review-budget":
        import reviews
        b = reviews.budget(root)
        if not b["over"]:
            die(f"review-budget: the budget is not spent ({len(b['reviews'])} review(s) since the last progress); "
                "go on with the research")
        rp = root / (a.report or "")
        if not a.report or not rp.is_file() or len(rp.read_text(encoding="utf-8", errors="replace").split()) < 40:
            die("review-budget: give --report, a plain review status in the project of at least 40 words (what was "
                "reviewed, what the reviews found that affects correctness, what is open or disputed, what next)")
    if a.reason == "safety-stop":
        if len(a.detail.split()) < 3:
            die("safety-stop: --detail names the step that was stopped (for example: librarian batch 2, items S01.R02.A1-A4)")
    elif len(a.detail.split()) < 6:
        die("--detail must say concretely why the work cannot go on (at least six words)")
    if a.reason == "needs-human" and not a.question:
        die("needs-human: give --question, the one decision only the human can make, with your recommended answer")
    if a.reason == "blocked":
        if not (a.tried and a.unblock):
            die("blocked: give --tried (what you tried) and --unblock (what would unblock it)")
        last_pause = max([p["seq"] for p in goal["pauses"]] + [goal["set"]["seq"]])
        n = len(_failed_attempts_since(recs, last_pause))
        if n < pol["min_failed_attempts_for_blocked"]:
            die(f"blocked needs at least {pol['min_failed_attempts_for_blocked']} logged failed attempts since "
                f"the goal or the last pause (found {n}). Try another route first, or run `kb.py stuck`.")
    if a.reason == "session-limit" and not a.unblock:
        die("session-limit: give --unblock with the exact command the next session starts with")
    st.append(log_path(root), {"kind": "goal_pause", "goal": goal["set"]["id"], "reason": a.reason,
                               "detail": a.detail, "question": a.question or "", "tried": a.tried or "",
                               "unblock": a.unblock or "", **({"request_id": a.request_id} if a.request_id else {}),
                               **({"report": a.report} if a.report else {})})
    if a.reason == "review-budget":
        print("pause recorded (review-budget). Stop now and give the human the review status. Start no review until "
              "progress is made or they decide (`goal.py resume --by human:<name> --decision ...`).")
    elif a.reason == "step-back":
        print("pause recorded (step-back). Stop now and give the human the report. Do not open more rounds until "
              "they decide (`goal.py resume --by human:<name> --decision ...`).")
    elif a.reason == "safety-stop":
        print("pause recorded (safety-stop). Stop now and tell the human which step was stopped"
              + (f" (request id {a.request_id})" if a.request_id else "") + ". Do not retry the step, reword it, "
              "run it on another model, or do it yourself in this session; the human decides what happens next.")
    else:
        print(f"pause recorded ({a.reason}). It lets you stop only until the next piece of work is logged.")


def cmd_resume(a, root):
    goal, _, _ = require_goal(root)
    if not (a.by or "").startswith("human:"):
        die("resume needs --by human:<name>: only the human decides whether to go on after a step-back")
    if len(a.decision.split()) < 4:
        die("--decision says what the human chose: go on with the same strategy, change course to ..., or stop")
    st.append(log_path(root), {"kind": "goal_resume", "goal": goal["set"]["id"], "by": a.by, "decision": a.decision})
    print(f"resumed by {a.by}: {a.decision}")


def cmd_done(a, root):
    goal, _, _ = require_goal(root)
    if goal["done"]:
        die("already done")
    res = evaluate(root, goal)
    bad = [(c, d) for c, (ok, d) in zip(goal["criteria"], res) if not ok]
    if bad:
        for c, d in bad:
            print(f"FAIL {c['k']} {c['text']}: {d}")
        die("the goal is not met; keep working on the criteria above", 2)
    st.append(log_path(root), {"kind": "goal_done", "goal": goal["set"]["id"], "summary": a.summary})
    print(f"{goal['set']['id']} done.")


def stop_decision(root, run_cmds=True):
    """(allowed, message). Used by check-stop and by the Stop hook."""
    goal, recs, last = load(root)
    if goal is None:
        return True, ("No goal is recorded in this project. If the user gave you a task, record it with "
                      "goal.py set before you continue.")
    if goal["done"]:
        return True, f"{goal['set']['id']} is done."
    res = evaluate(root, goal, run_cmds=run_cmds)
    unmet = [(c, d) for c, (ok, d) in zip(goal["criteria"], res) if not ok]
    if not unmet:
        return True, "Every criterion passes. Run `goal.py done --summary ...` and report the result."
    if goal["pauses"] and goal["pauses"][-1]["seq"] == last:
        p = goal["pauses"][-1]
        return True, f"Paused ({p['reason']}): {p['detail']}"
    if stepped_back(recs):
        return True, "Stepped back: the status report is with the human, who decides whether and how to go on."
    ok_more, why_more = progress_gate(root)
    if not ok_more:
        return False, why_more
    nxt = next_hint(root, recs)
    lines = [f"The user's goal is not met yet, so do not stop and do not wait for instructions. "
             f"Goal {goal['set']['id']}: {goal['set']['goal']}",
             "Unmet:"] + [f"  {c['k']} {c['text']} -> {d}" for c, d in unmet]
    if nxt:
        lines.append(f"Last recorded next step: {nxt}")
    lines += ["Continue with the first unmet criterion now. Finishing a sub-step (restating or formalizing "
              "the problem, a plan, one lemma, one section) is not a reason to stop. Report progress in the "
              "log and keep working in the same turn.",
              "Stop only for a reason that goal.py pause accepts: needs-human (a decision only the human can "
              "make), blocked (after logged failed attempts), budget, external-wait, session-limit, "
              "safety-stop, or step-back (a plain status report after many rounds without progress).",
              "Before another attempt, say why the last one failed in the mathematics and why the next one avoids "
              "that cause. Do not try variants without a reason they should work.",
              "If a platform safety check or a denied permission stopped a step (yours or a subagent's), that is "
              "always a valid reason: record `goal.py pause --reason safety-stop --detail \"<the step>\"` and stop. "
              "Do not retry it, reword it, run it on another model or take it over yourself."]
    return False, "\n".join(lines)


def next_hint(root, recs):
    for e in reversed(recs):
        if e["kind"] == "round_close" and e.get("next"):
            return f"{e['id']}: {e['next']}"
    return ""


def cmd_status(a, root):
    goal, _, last = require_goal(root)
    print(f"{goal['set']['id']}: {goal['set']['goal']}")
    print(f"  source: {goal['set']['source']}")
    for c, (ok, d) in zip(goal["criteria"], evaluate(root, goal, run_cmds=not a.no_cmd)):
        print(f"  {'PASS' if ok else 'FAIL'} {c['k']} {c['text']}  [{d}]")
    if goal["done"]:
        print(f"  DONE: {goal['done']['summary']}")
    elif goal["pauses"]:
        p = goal["pauses"][-1]
        live = "in force" if p["seq"] == last else "lapsed (work was logged after it)"
        print(f"  last pause: {p['reason']} ({live}): {p['detail']}")
    if goal["stalls"]:
        print(f"  WARNING the agent stopped {len(goal['stalls'])} time(s) without finishing and without a "
              "valid reason (see goal_stall in the log)")
    if goal.get("caps"):
        print(f"  note: {len(goal['caps'])} session(s) ended at the limit of automatic continuations "
              "(max_blocks_per_session); the goal was not finished in them")


def cmd_next(a, root):
    goal, recs, _ = require_goal(root)
    if goal["done"]:
        print(f"{goal['set']['id']} is done. Ask the human for the next goal.")
        return
    res = evaluate(root, goal, run_cmds=not a.no_cmd)
    unmet = [c for c, (ok, _) in zip(goal["criteria"], res) if not ok]
    print(f"Goal {goal['set']['id']}: {goal['set']['goal']}")
    if unmet:
        print(f"Work on: {unmet[0]['k']} {unmet[0]['text']}")
        for c in unmet[1:]:
            print(f"   then: {c['k']} {c['text']}")
    else:
        print("All criteria pass: run goal.py done.")
    h = next_hint(root, recs)
    if h:
        print(f"Last recorded next step: {h}")


def cmd_check_stop(a, root):
    ok, msg = stop_decision(root, run_cmds=not a.no_cmd)
    print(msg)
    sys.exit(0 if ok else 2)


def cmd_check(a, root):
    probs = st.verify_chain(log_path(root))
    goal, recs, _ = load(root)
    ids = [e["id"] for e in recs if e["kind"] == "goal_set"]
    if len(ids) != len(set(ids)):
        probs.append("two goal_set records share an id")
    for e in recs:
        if e["kind"] == "goal_set" and e.get("supersedes") and not str(e.get("by", "")).startswith("human:"):
            probs.append(f"{e['id']} replaced an open goal without the human")
    for p in probs:
        print(f"ERROR {p}")
    if not probs:
        print("goal: OK" + (f" ({goal['set']['id']}{', done' if goal and goal['done'] else ''})" if goal else
                            " (no goal recorded)"))
    sys.exit(1 if probs else 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("set")
    s.add_argument("--goal", required=True)
    s.add_argument("--source", default="")
    s.add_argument("--done-when", action="append", default=[])
    s.add_argument("--by")
    s = sub.add_parser("meet")
    s.add_argument("k")
    s.add_argument("--evidence", required=True)
    s = sub.add_parser("pause")
    s.add_argument("--reason", required=True, choices=REASONS)
    s.add_argument("--detail", required=True)
    s.add_argument("--question")
    s.add_argument("--tried")
    s.add_argument("--unblock")
    s.add_argument("--request-id", help="safety-stop: the request id the platform showed, if any")
    s.add_argument("--report", help="step-back: the plain status report written for the human")
    s = sub.add_parser("resume")
    s.add_argument("--by", required=True)
    s.add_argument("--decision", required=True)
    s = sub.add_parser("done")
    s.add_argument("--summary", required=True)
    for name in ("status", "next", "check-stop"):
        s = sub.add_parser(name)
        s.add_argument("--no-cmd", action="store_true", help="do not run cmd: criteria (they count as unmet)")
    sub.add_parser("check")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else st.find_root()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    {"set": cmd_set, "meet": cmd_meet, "pause": cmd_pause, "done": cmd_done, "status": cmd_status,
     "next": cmd_next, "check-stop": cmd_check_stop, "check": cmd_check, "resume": cmd_resume}[a.cmd](a, root)


if __name__ == "__main__":
    main()
