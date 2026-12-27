#!/usr/bin/env python3
"""Research log: steps, rounds and attempts, append-only.

    rlog.py step open S03 --title "Bound the border rank" --goal "..."
    rlog.py round open S03 --goal "..." --hypothesis "..." [--bet B01]   -> S03.R01
            (with --bet, the round is refused unless `bets.py allow B01` says yes;
             a round with no --bet is a probe of one question; after max_probes_per_step failed
             probes in a row on a step, or max_rounds_without_progress rounds with no step closed,
             no new round opens: open a bet with a reason, or step back (goal.py))
    rlog.py attempt S03.R01 --method "..." --result failed \
            --why "root cause" --lesson "what this teaches" [--revive-if "..."] [--artifact path ...]
            [--origin "where the idea came from: analogy with X, special case of C012,
                       pattern in scratch/figures/f3.png, failure of S02.R01.A2, [Ref]"]
    rlog.py round close S03.R01 --summary "..." --next "..."
    rlog.py lesson  --from S03.R01.A2 --text "..."
    rlog.py method  --from S03.R02.A1 --name "..." --when "..." --steps "..." [--limits "..."]
    rlog.py correct --target S03.R01.A2 --text "what was wrong in that entry"
    rlog.py step close S03 --outcome "..."
    rlog.py search <words>        # look for earlier attempts before trying something
                                  # (round open also prints `kb.py brief` for its goal)
    rlog.py render                # write log/LOG.md, dead-ends.md, methods.md, lessons.md, provenance.md
    rlog.py check                 # hash chain, missing fields, open rounds
    rlog.py calibration           # were the --expected predictions on attempts right?

Attempts can carry --expected (the result you predicted before running it),
--tag move:<name> (which approach it was: specialize, generalize, analogy ...; `kb.py stuck` uses both) and
--pattern "<short name of the reusable core>" (the same name each time the same method is used: at the
third use an induction card is due, `generalize.py induce`, and the round cannot close without it).

Source of truth: log/events.jsonl (hash-chained, never edited). The .md files
are generated views; edit nothing by hand.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

RESULTS = ("worked", "failed", "partial", "inconclusive", "abandoned")
NEEDS_WHY = ("failed", "partial", "inconclusive", "abandoned")


def log_path(root: Path) -> Path:
    return root / "log" / "events.jsonl"


def events(root):
    return st.read(log_path(root))


def die(msg):
    sys.exit(f"rlog: {msg}")


def _artifacts(root, paths):
    out = []
    for p in paths or []:
        fp = (root / p) if not Path(p).is_absolute() else Path(p)
        if not fp.exists():
            die(f"artifact not found: {p}")
        out.append({"path": str(fp.relative_to(root)) if fp.is_relative_to(root) else str(fp),
                    "sha256": st.sha256_file(fp) if fp.is_file() else None})
    return out


def state(evs):
    steps, rounds, attempts = {}, {}, {}
    for e in evs:
        k = e["kind"]
        if k == "step_open":
            steps[e["id"]] = {"open": e, "close": None}
        elif k == "step_close":
            steps.setdefault(e["id"], {"open": None, "close": None})["close"] = e
        elif k == "round_open":
            rounds[e["id"]] = {"open": e, "close": None}
        elif k == "round_close":
            rounds.setdefault(e["id"], {"open": None, "close": None})["close"] = e
        elif k == "attempt":
            attempts[e["id"]] = e
    return steps, rounds, attempts


def cmd_step(a, root):
    evs = events(root)
    steps, rounds, _ = state(evs)
    if a.action == "open":
        if not re.fullmatch(r"S\d{2,}", a.id):
            die("step ids look like S01, S02, ...")
        if a.id in steps:
            die(f"{a.id} already exists")
        if not a.goal:
            die("--goal is required: what this step must establish")
        r = st.append(log_path(root), {"kind": "step_open", "id": a.id, "title": a.title or "", "goal": a.goal})
    else:
        if a.id not in steps:
            die(f"no step {a.id}")
        open_r = [r for r, v in rounds.items() if r.startswith(a.id + ".") and v["close"] is None]
        if open_r:
            die(f"close these rounds first: {', '.join(open_r)}")
        if not a.outcome:
            die("--outcome is required")
        r = st.append(log_path(root), {"kind": "step_close", "id": a.id, "outcome": a.outcome})
        _kb_nudge(root)
    print(r["id"])


def cmd_round(a, root):
    evs = events(root)
    steps, rounds, attempts = state(evs)
    if a.action == "open":
        step = a.id
        if step not in steps:
            die(f"open step {step} first")
        if steps[step]["close"]:
            die(f"{step} is closed")
        n = 1 + sum(1 for r in rounds if r.startswith(step + "."))
        rid = f"{step}.R{n:02d}"
        if not a.goal:
            die("--goal is required")
        rec = {"kind": "round_open", "id": rid, "goal": a.goal, "hypothesis": a.hypothesis or ""}
        try:
            import survey as _survey
            ok_s, why_s = _survey.gate_step(root, step)
        except ImportError:
            ok_s, why_s = True, ""
        if not ok_s:
            die(f"no round: {why_s}")
        try:
            import goal as _goal
            ok_p, why_p = _goal.progress_gate(root)
        except Exception:  # noqa: BLE001
            ok_p, why_p = True, ""
        if not ok_p:
            die(f"no new round: {why_p}")
        if not a.bet:
            import bets as _bets
            ok, why = _bets.probe_allowance(root, step)
            if not ok:
                die(f"no probe round: {why}")
        if a.bet:
            import bets as _bets
            all_bets, _ = _bets.load(root)
            if a.bet not in all_bets:
                die(f"no bet {a.bet}: open it with `bets.py open {a.bet} ...`")
            ok, why, need = _bets.allowance(all_bets[a.bet], _bets.policy(root))
            if not ok:
                die(f"no round on {a.bet}: {why}. Next: {need}")
            rec["bet"] = a.bet
        st.append(log_path(root), rec)
        print(rid)
        if a.bet:
            print(f"{a.bet}: {why}")
        try:
            import tomllib
            budget = tomllib.loads((root / "policy.toml").read_text())["budget"]["rounds_per_step"]
        except Exception:
            budget = None
        if budget and n > budget:
            print(f"warning: {step} is on round {n}, over the budget of {budget} rounds. Review the plan: "
                  "change approach, or close the step as abandoned with its reason.")
        try:
            line = _survey.step_line(root, step)
            if line:
                print(line)
        except NameError:
            pass
        _kb_brief(root, " ".join([steps[step]["open"]["goal"] if steps[step]["open"] else "", a.goal,
                                  a.hypothesis or ""]))
    else:
        rid = a.id
        if rid not in rounds:
            die(f"no round {rid}")
        if rounds[rid]["close"]:
            die(f"{rid} is already closed")
        mine = [x for x in attempts if x.startswith(rid + ".")]
        if not mine:
            die(f"{rid} has no attempts: record what was tried (even 'abandoned') before closing")
        if not a.summary or not a.next:
            die("--summary and --next are both required")
        try:
            import generalize
            due = [(n, ids) for n, ids in generalize.induction_due(root) if any(x in mine for x in ids)]
        except Exception:  # noqa: BLE001  never block a close because the check itself broke
            due = []
        if due:
            n, ids = due[0]
            die(f"{rid} used '{n}' {len(ids)} times ({', '.join(ids[:6])}) and no induction card covers it. "
                f"Record one first (a few lines): `generalize.py induce --members {','.join(ids)} --name ... "
                "--common ... --varies ... --general ... --known ... --check ... --result ...`, or "
                "`--skip \"why they share no useful common form\"` (references/generalization.md §1)")
        st.append(log_path(root), {"kind": "round_close", "id": rid, "summary": a.summary, "next": a.next})
        _keep_snapshot(root)
        _state_card(root)
        print(rid)
        _kb_nudge(root)


def _kb():
    try:
        import kb
        return kb
    except Exception:
        return None


def _kb_brief(root, text):
    """The consult step: show what the knowledge base already knows before work starts."""
    kb = _kb()
    if kb and ((root / "methodology").exists() or (root / "knowledge").exists()):
        try:
            print()
            kb.brief(root, text, limit=6)
        except Exception as e:  # the log must never fail because the brief did
            print(f"(kb brief skipped: {e})")


def _synthesis_nudge(root):
    try:
        import generalize
        is_due, n = generalize.due(root)
        if is_due:
            print(f"synthesis: {n} rounds closed since the last synthesis review. Hand `generalize.py candidates` "
                  "and results/ to the synthesizer subagent (.claude/agents/synthesizer.md): it lifts families of "
                  "small results into general lemmas that the next rounds can reuse.")
    except Exception as e:  # noqa: BLE001
        print(f"(synthesis check skipped: {e})")


def _state_card(root):
    """Refresh STATE.md for the next session, and say if the cache prefix changed during this one."""
    try:
        import state
        (root / "STATE.md").write_text(state.card(root), encoding="utf-8")
        f = state.stable_findings(root)
        if f:
            print("cache: " + "; ".join(f"[{c}] {m.split(':')[0]}" for c, m in f[:3]) + " (state.py stable)")
    except Exception as e:  # noqa: BLE001
        print(f"(state card skipped: {e})")


def _keep_snapshot(root):
    """Record every kept file (Lean sources, figures, runs, code) so a later deletion is caught."""
    try:
        import keep
        if keep.snapshot(root, quiet=True):
            print("keep: kept files are missing since the last round (keep.py check); restore them before going on")
    except Exception as e:  # noqa: BLE001  the log must never fail because the snapshot did
        print(f"(keep snapshot skipped: {e})")


def _kb_nudge(root):
    _synthesis_nudge(root)
    kb = _kb()
    if not kb or not ((root / "methodology").exists() or (root / "knowledge").exists()):
        return
    try:
        every = kb.policy(root).get("consolidate_every")
        n, since = len(kb.pending(root)), kb.rounds_since_consolidation(root)
        if every and n and since >= every:
            print(f"consolidate: {since} rounds closed since the last consolidation and {n} item(s) not yet "
                  "distilled. Run `kb.py pending`, turn them into cases / methods / theorems / pitfalls "
                  "(or skip them with a reason), then `kb.py render`.")
    except Exception as e:
        print(f"(kb check skipped: {e})")


def cmd_attempt(a, root):
    evs = events(root)
    _, rounds, attempts = state(evs)
    rid = a.round
    if rid not in rounds:
        die(f"no round {rid}")
    if rounds[rid]["close"]:
        die(f"{rid} is closed: open a new round")
    if a.result not in RESULTS:
        die(f"--result must be one of {RESULTS}")
    if a.result in NEEDS_WHY and not (a.why and a.lesson):
        die(f"a {a.result} attempt needs --why (the root cause, not the symptom) and --lesson")
    if a.expected and a.expected not in RESULTS:
        die(f"--expected must be one of {RESULTS}")
    if a.result == "worked" and not (a.artifact or a.evidence):
        die("a worked attempt needs --evidence or --artifact showing it worked")
    n = 1 + sum(1 for x in attempts if x.startswith(rid + "."))
    aid = f"{rid}.A{n}"
    rec = {"kind": "attempt", "id": aid, "method": a.method, "result": a.result,
           "why": a.why or "", "lesson": a.lesson or "", "evidence": a.evidence or "",
           "revive_if": a.revive_if or "", "tags": a.tag or [], "expected": a.expected or "",
           "artifacts": _artifacts(root, a.artifact)}
    if a.origin:
        rec["origin"] = a.origin
    if a.pattern:
        rec["pattern"] = a.pattern
    st.append(log_path(root), rec)
    print(aid)
    try:
        import generalize
        note = generalize.attempt_note(root, aid)
        if note:
            print(note)
    except Exception as e:  # noqa: BLE001  the log must never fail because the check did
        print(f"(induction check skipped: {e})")
    if not a.origin:
        print("hint: say where this idea came from next time with --origin (the paper's motivation remarks are built from it)")
    if a.result == "worked":
        print("hint: if this method is reusable, record it with `rlog.py method --from", aid, "...`")


def cmd_lesson(a, root):
    need_source(a, root)
    n = 1 + sum(1 for e in events(root) if e["kind"] == "lesson")
    r = st.append(log_path(root), {"kind": "lesson", "id": f"L{n:03d}", "from": a.src, "text": a.text})
    print(r["id"])


def known_ids(root):
    return {e.get("id") for e in events(root) if e.get("id")}


def need_source(a, root):
    if a.src not in known_ids(root):
        die(f"--from {a.src}: no such step, round or attempt in the log (ids look like S01, S01.R01, S01.R01.A1)")


def cmd_method(a, root):
    need_source(a, root)
    n = 1 + sum(1 for e in events(root) if e["kind"] == "method")
    r = st.append(log_path(root), {"kind": "method", "id": f"M{n:03d}", "from": a.src, "name": a.name,
                                   "when": a.when, "steps": a.steps, "limits": a.limits or ""})
    print(r["id"])


def cmd_correct(a, root):
    ids = {e.get("id") for e in events(root)}
    if a.target not in ids:
        die(f"no entry {a.target}")
    r = st.append(log_path(root), {"kind": "correction", "target": a.target, "text": a.text})
    print(f"correction #{r['seq']} -> {a.target}")


def cmd_search(a, root):
    words = [w.lower() for w in a.words]
    for e in events(root):
        blob = " ".join(str(v) for v in e.values() if isinstance(v, (str, list))).lower()
        if all(w in blob for w in words):
            label = e.get("id") or e.get("target")
            short = e.get("method") or e.get("name") or e.get("text") or e.get("goal") or e.get("summary") or ""
            res = f" [{e['result']}]" if "result" in e else ""
            print(f"{label}{res} {e['kind']}: {short[:120]}")
            if e.get("why"):
                print(f"    why: {e['why'][:160]}")


def render(root):
    evs = events(root)
    steps, rounds, attempts = state(evs)
    corr = {}
    for e in evs:
        if e["kind"] == "correction":
            corr.setdefault(e["target"], []).append(e)
    L = ["# Research log", "", "Generated from `log/events.jsonl` by `rlog.py render`. Do not edit.", ""]
    for sid, s in steps.items():
        o = s["open"] or {"title": "(open record missing: run check)", "goal": "?", "ts": "?"}
        L += [f"## {sid} {o['title']}", "", f"- **Goal:** {o['goal']}", f"- **Opened:** {o['ts']}"]
        if s["close"]:
            L.append(f"- **Outcome ({s['close']['ts']}):** {s['close']['outcome']}")
        L.append("")
        for rid, r in rounds.items():
            if not rid.startswith(sid + "."):
                continue
            ro = r["open"] or {"goal": "(open record missing: run check)", "hypothesis": ""}
            L += [f"### {rid}", "", f"- Goal: {ro['goal']}"]
            if ro["hypothesis"]:
                L.append(f"- Hypothesis: {ro['hypothesis']}")
            if ro.get("bet"):
                L.append(f"- Bet: {ro['bet']}")
            for aid, at in attempts.items():
                if not aid.startswith(rid + "."):
                    continue
                L.append(f"- **{aid} [{at['result'].upper()}]** {at['method']}"
                         + (f" (expected: {at['expected']})" if at.get("expected") else ""))
                for key, lab in (("origin", "Origin"), ("evidence", "Evidence"), ("why", "Why"), ("lesson", "Lesson"),
                                 ("revive_if", "Revive if")):
                    if at.get(key):
                        L.append(f"  - {lab}: {at[key]}")
                for art in at["artifacts"]:
                    L.append(f"  - Artifact: `{art['path']}`" + (f" (sha256 {art['sha256'][:12]})" if art["sha256"] else ""))
                for c in corr.get(aid, []):
                    L.append(f"  - *Correction ({c['ts']}):* {c['text']}")
            if r["close"]:
                L += [f"- Summary: {r['close']['summary']}", f"- Next: {r['close']['next']}"]
            else:
                L.append("- *(round still open)*")
            L.append("")
    (root / "log" / "LOG.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    D = ["# Dead ends (failed, partial, inconclusive or abandoned attempts)", "",
         "Read this before trying an approach. Generated; do not edit.", "",
         "| Attempt | Result | Method | Why it failed | Lesson | Revive if |", "|---|---|---|---|---|---|"]
    for aid, at in attempts.items():
        if at["result"] in NEEDS_WHY:
            cell = lambda s: (s or "").replace("|", "\\|").replace("\n", " ")
            D.append(f"| {aid} | {at['result']} | {cell(at['method'])} | {cell(at['why'])} | "
                     f"{cell(at['lesson'])} | {cell(at['revive_if'])} |")
    (root / "log" / "dead-ends.md").write_text("\n".join(D) + "\n", encoding="utf-8")

    M = ["# Methods that worked", "", "Generated; do not edit.", ""]
    for e in evs:
        if e["kind"] == "method":
            M += [f"## {e['id']} {e['name']} (from {e['from']})", "", f"- When to use: {e['when']}",
                  f"- Steps: {e['steps']}"] + ([f"- Limits: {e['limits']}"] if e["limits"] else []) + [""]
    (root / "log" / "methods.md").write_text("\n".join(M) + "\n", encoding="utf-8")

    Ls = ["# Lessons", "", "Generated; do not edit.", ""]
    for e in evs:
        if e["kind"] == "lesson":
            Ls.append(f"- **{e['id']}** (from {e['from']}): {e['text']}")
    (root / "log" / "lessons.md").write_text("\n".join(Ls) + "\n", encoding="utf-8")
    FIG = (".png", ".pdf", ".svg", ".jpg", ".jpeg", ".gif", ".mp4", ".ggb", ".html")
    cell = lambda s: (s or "").replace("|", "\\|").replace("\n", " ")
    P = ["# Idea provenance", "",
         "Where each attempted idea came from (`--origin`) and the figures logged with it.",
         "The paper's motivation sentences and \"how we found this\" remarks MUST be taken from here",
         "(<this skill>/modules/paper/references/writing/exposition.md). Generated; do not edit.", "",
         "| Attempt | Result | Method | Origin | Figures |", "|---|---|---|---|---|"]
    missing = 0
    for aid, at in attempts.items():
        figs = ", ".join(f"`{x['path']}`" for x in at["artifacts"] if x["path"].lower().endswith(FIG))
        if not at.get("origin"):
            missing += 1
        P.append(f"| {aid} | {at['result']} | {cell(at['method'])} | {cell(at.get('origin')) or '(not recorded)'} | {figs} |")
    if missing:
        P += ["", f"{missing} attempt(s) have no recorded origin. Do not invent one for the paper: "
              "write \"we found this by …\" only from a record, or leave the motivation out."]
    (root / "log" / "provenance.md").write_text("\n".join(P) + "\n", encoding="utf-8")
    print("rendered log/LOG.md, dead-ends.md, methods.md, lessons.md, provenance.md")


def calibration(root):
    """Compare predicted and actual results of attempts: a check on how well we judge our own ideas."""
    _, _, attempts = state(events(root))
    rows = [a for a in attempts.values() if a.get("expected")]
    if not rows:
        print("no attempt carries --expected yet")
        return 0
    hit = sum(1 for a in rows if a["expected"] == a["result"])
    over = sum(1 for a in rows if a["expected"] == "worked" and a["result"] != "worked")
    under = sum(1 for a in rows if a["expected"] != "worked" and a["result"] == "worked")
    print(f"{len(rows)} predicted attempts: {hit} right, {over} expected to work but did not, "
          f"{under} worked against expectation")
    if over > 2 * max(under, 1):
        print("pattern: optimistic. Look for a cheap way to falsify an idea before investing in it.")
    elif under > 2 * max(over, 1):
        print("pattern: pessimistic. Ideas you doubted have been working; try the bold option sooner.")
    return 0


def check(root) -> int:
    probs = st.verify_chain(log_path(root))
    evs = events(root)
    probs += [f"{k} {i} is closed but its open record is missing"
              for k, d in zip(("step", "round"), state(evs)[:2]) for i, v in d.items() if v["open"] is None]
    _, rounds, attempts = state(evs)
    warns = [f"round {r} is still open" for r, v in rounds.items() if v["close"] is None]
    from_ids = {e["from"] for e in evs if e["kind"] == "method"}
    warns += [f"{a} worked but has no method record (fine if it is not reusable)"
              for a, v in attempts.items() if v["result"] == "worked" and a not in from_ids]
    for art_owner, at in attempts.items():
        for art in at["artifacts"]:
            p = root / art["path"]
            if art["sha256"] and (not p.exists() or st.sha256_file(p) != art["sha256"]):
                warns.append(f"{art_owner}: artifact {art['path']} changed or vanished since it was logged")
    for p in probs:
        print("ERROR", p)
    for w in warns:
        print("warn ", w)
    print(f"{len(evs)} events, {len(probs)} errors, {len(warns)} warnings")
    return 1 if probs else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="project root (default: the folder above that holds RESEARCH.md)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("step"); s.add_argument("action", choices=["open", "close"]); s.add_argument("id")
    s.add_argument("--title"); s.add_argument("--goal"); s.add_argument("--outcome")
    r = sub.add_parser("round"); r.add_argument("action", choices=["open", "close"]); r.add_argument("id")
    r.add_argument("--goal"); r.add_argument("--hypothesis"); r.add_argument("--summary"); r.add_argument("--next")
    r.add_argument("--bet", help="the bet this round spends budget on (bets.py); leave out for a probe")
    t = sub.add_parser("attempt"); t.add_argument("round"); t.add_argument("--method", required=True)
    t.add_argument("--result", required=True); t.add_argument("--why"); t.add_argument("--lesson")
    t.add_argument("--evidence"); t.add_argument("--revive-if"); t.add_argument("--artifact", action="append")
    t.add_argument("--tag", action="append"); t.add_argument("--expected", help="the result you predicted beforehand")
    t.add_argument("--origin", help="where the idea came from (analogy, special case, figure, failed attempt, reference)")
    t.add_argument("--pattern", help="short name of the reusable core of the method, the same each time it is used")
    l = sub.add_parser("lesson"); l.add_argument("--from", dest="src", required=True); l.add_argument("--text", required=True)
    m = sub.add_parser("method"); m.add_argument("--from", dest="src", required=True); m.add_argument("--name", required=True)
    m.add_argument("--when", required=True); m.add_argument("--steps", required=True); m.add_argument("--limits")
    c = sub.add_parser("correct"); c.add_argument("--target", required=True); c.add_argument("--text", required=True)
    q = sub.add_parser("search"); q.add_argument("words", nargs="+")
    sub.add_parser("render"); sub.add_parser("check"); sub.add_parser("calibration")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else st.find_root()
    return {"step": cmd_step, "round": cmd_round, "attempt": cmd_attempt, "lesson": cmd_lesson,
            "method": cmd_method, "correct": cmd_correct, "search": cmd_search,
            "render": lambda a, r: render(r), "check": lambda a, r: check(r),
            "calibration": lambda a, r: calibration(r)}[a.cmd](a, root)


if __name__ == "__main__":
    sys.exit(main() or 0)
