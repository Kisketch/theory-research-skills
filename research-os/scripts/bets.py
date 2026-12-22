#!/usr/bin/env python3
"""Bets: planned lines of attack, each with a reason it could work, a budget, kill criteria and red-team reviews.

("Bet" is only the command's name. A line of attack is chosen for the reason it could work, not for the size
of a hoped-for payoff, and it ends when a kill criterion fires or the red team kills it.)

The explorer (the optimistic main agent) opens a bet; the red team (a pessimistic reviewer in a fresh
context) reviews it; the explorer answers every review. This script decides whether another round may be
spent on the bet, so that neither an over-optimistic nor an over-pessimistic model sets the pace alone.

    bets.py open B01 --title "..." --plan "the approach" --deliver "what it produces if it works" \
            --why-it-could-work "the mechanism: the structure it uses, the known result it adapts, or the
                                 small cases that suggest it" [--upside "why that matters"] --p 0.3 --budget 4 \
            --kill-if "observable condition that ends the bet" [--kill-if ...] \
            --milestone "what must be true when half the budget is spent" [--author explorer]
    bets.py review B01 --by red-team-<session> --verdict go|revise|kill --p-fail 0.7 \
            --objection "..." --objection "..." --objection "..."   (strongest first; policy sets the minimum)
            --test "cheap test that would settle the strongest objection" \
            [--relied-on "evidence that justifies a GO"] [--extend N] [--report redteam/RT001-B01.md]
    bets.py respond B01 --action revise|drop|accept --text "..." \
            [--plan "..." --budget N --kill-if "..." --milestone "..." --why-it-could-work "..."]
            (revise replaces these; after a KILL a revision needs a new --why-it-could-work)
    bets.py kill B01 --fired "which kill-if fired, with the evidence" --why "..." --lesson "..." [--revive-if "..."]
    bets.py close B01 --outcome paid|killed|parked|dropped --why "..." --lesson "..." \
            [--evidence "..."] [--revive-if "..."]
    bets.py extend B01 --by human:<name> --rounds N --reason "..."   (only past policy's hard cap)
    bets.py allow B01       # exit 0 if one more round may be opened on B01; prints the reason either way
    bets.py status [B01]    # every bet: rounds used / granted, last verdict, what is needed next
    bets.py calibration     # is the explorer too optimistic, is the red team too harsh or too soft?
    bets.py check

`rlog.py round open S03 --bet B01 ...` calls `allow` and refuses the round when it says no. A round with
no --bet is a probe: a short test of one stated question. After `max_probes_per_step` probes in a row on a step
with no attempt that worked, more work on the step needs a bet with a reason it could work, or a step back.

Source of truth: log/events.jsonl (the same hash-chained file as rlog.py). Rules: policy.toml [bets].
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

VERDICTS = ("go", "revise", "kill")
ACTIONS = ("revise", "drop", "accept")      # "probe" (a rebuttal round after a KILL) was removed
OUTCOMES = ("paid", "killed", "parked", "dropped")
DEFAULTS = {"free_rounds": 2, "min_objections": 3, "min_objections_rereview": 1, "max_rounds_per_bet": 12,
            "kills_before_park": 2, "exploration_window": 4, "max_probes_per_step": 4}
MIN_MECHANISM_WORDS = 12
VAGUE = re.compile(r"^\s*(it'?s |this is |too )?(hard|difficult|risky|unlikely|ambitious|complicated|"
                   r"might not work|may not work|not promising)\.?\s*$", re.I)


def die(msg, code=1):
    print(f"bets: {msg}", file=sys.stderr)
    sys.exit(code)


def log_path(root):
    return root / "log" / "events.jsonl"


def policy(root):
    try:
        import tomllib
        got = tomllib.loads((root / "policy.toml").read_text(encoding="utf-8")).get("bets", {})
    except Exception:
        got = {}
    return {**DEFAULTS, **got}


def load(root):
    """Replay the log into one dict per bet."""
    bets, order = {}, []
    for e in st.read(log_path(root)):
        k = e["kind"]
        if k == "bet_open":
            bets[e["id"]] = {"open": e, "plan": e["plan"], "budget": e["budget"], "kill_if": e["kill_if"],
                             "milestone": e["milestone"], "events": [], "rounds": [], "close": None,
                             "extra": 0}
            order.append(e["id"])
        elif k in ("bet_review", "bet_response", "bet_extend") and e.get("bet") in bets:
            b = bets[e["bet"]]
            b["events"].append(e)
            if k == "bet_response" and e["action"] == "revise":
                for f in ("plan", "budget", "kill_if", "milestone", "mechanism"):
                    if e.get(f):
                        b[f] = e[f]
            if k == "bet_extend":
                b["extra"] += e["rounds"]
        elif k == "bet_close" and e.get("bet") in bets:
            bets[e["bet"]]["close"] = e
        elif k == "round_open" and e.get("bet") in bets:
            bets[e["bet"]]["rounds"].append(e["id"])
            bets[e["bet"]]["events"].append({"kind": "round", "id": e["id"]})
    return bets, order


def allowance(b, pol):
    """(may_open_another_round, reason, what_is_needed_next)."""
    if b["close"]:
        return False, f"closed as {b['close']['outcome']}", "open a new bet if new evidence revives it"
    used = len(b["rounds"])
    cap = pol["max_rounds_per_bet"] + b["extra"]
    if used >= cap:
        return False, f"{used} rounds used, the hard cap is {cap}", \
            "ask the human (`bets.py extend --by human:<name>`) or close the bet"
    reviews = [e for e in b["events"] if e["kind"] == "bet_review"]
    if not reviews:
        free = pol["free_rounds"]
        if used < free:
            return True, f"free round {used + 1} of {free} allowed before a red-team review", ""
        return False, "the free rounds are spent and the red team has not reviewed this bet", \
            "ask the red team for a review"
    # Look at what happened after the latest review.
    last_i = max(i for i, e in enumerate(b["events"]) if e["kind"] == "bet_review")
    last = b["events"][last_i]
    after = b["events"][last_i + 1:]
    responses = [e for e in after if e["kind"] == "bet_response"]
    rounds_after = [e for e in after if e["kind"] == "round"]
    streak = 0
    for e in reversed(reviews):
        if e["verdict"] != "kill":
            break
        streak += 1
    if last["verdict"] == "kill" and streak >= pol["kills_before_park"]:
        return False, f"{streak} kill verdicts in a row", \
            "close the bet as parked with a revive-if; reopen only as a new bet that cites new evidence"
    if last["verdict"] == "go":
        granted = last["granted_until"]
        if used < granted:
            return True, f"GO: round {used + 1} of {granted} granted", ""
        return False, f"the {granted} rounds granted by the last GO are spent", \
            "ask the red team to re-review; an extension needs the milestone met (`--extend N`)"
    if not responses:
        return False, f"the last verdict was {last['verdict'].upper()} and the explorer has not answered it", \
            "answer with `bets.py respond` (revise with a new reason it could work, or drop)"
    resp = responses[-1]
    if resp["action"] == "probe" and last["verdict"] == "kill":
        if not rounds_after:
            return True, "one rebuttal round allowed (a response recorded before rebuttal probes were removed)", ""
        return False, "the rebuttal probe is done", "ask the red team to re-review with the probe's result"
    if resp["action"] in ("revise", "probe"):
        return False, "the bet was revised (or probed) and has not been re-reviewed", "ask the red team to re-review"
    if resp["action"] == "accept":
        return False, f"the explorer accepted the {last['verdict'].upper()}", "close the bet"
    return False, "the explorer dropped the bet", "close the bet as dropped"


def nonvague(objs):
    bad = [o for o in objs if VAGUE.match(o) or len(o.split()) < 5]
    return bad


def cmd_open(a, root):
    bets, _ = load(root)
    if not re.fullmatch(r"B\d{2,}", a.id):
        die("bet ids look like B01, B02, ...")
    if a.id in bets:
        die(f"{a.id} already exists")
    if not (0 < a.p < 1):
        die("--p is your probability that the bet delivers, strictly between 0 and 1")
    if a.budget < 1:
        die("--budget is a number of rounds, at least 1")
    if not a.kill_if:
        die("give at least one --kill-if: an observable condition that ends the bet, decided before you start")
    mech = (a.why_it_could_work or "").strip()
    if len(mech.split()) < MIN_MECHANISM_WORDS or VAGUE.match(mech):
        die("--why-it-could-work is required: in at least 12 words, the mechanism by which this route could "
            "succeed (the structure it exploits, the known result it adapts, or what small cases showed). "
            "Hope, a large payoff or 'nothing else worked' is not a reason")
    rec = {"kind": "bet_open", "id": a.id, "title": a.title, "plan": a.plan, "deliver": a.deliver,
           "mechanism": mech, "upside": a.upside or "", "p": a.p, "budget": a.budget, "kill_if": a.kill_if, "milestone": a.milestone,
           "author": a.author}
    st.append(log_path(root), rec)
    print(a.id)
    pol = policy(root)
    print(f"next: up to {pol['free_rounds']} free round(s) now (`rlog.py round open <step> --bet {a.id}`), "
          f"then a red-team review before more rounds.")


def need_bet(bets, bid):
    if bid not in bets:
        die(f"no bet {bid}")
    if bets[bid]["close"]:
        die(f"{bid} is closed")
    return bets[bid]


def cmd_review(a, root):
    bets, _ = load(root)
    b = need_bet(bets, a.id)
    pol = policy(root)
    if not a.by.startswith("red-team"):
        die("--by must name the red team (red-team-<session or name>)")
    if a.by == b["open"]["author"]:
        die("the red team cannot be the bet's author")
    if a.verdict not in VERDICTS:
        die(f"--verdict must be one of {VERDICTS}")
    if not (0 < a.p_fail < 1):
        die("--p-fail is the red team's probability that the bet does not deliver, strictly between 0 and 1")
    objs = a.objection or []
    # A first review argues the whole bet; a re-review reads only what changed since the last review (the
    # revision, the probe's result or the milestone) and objects to that, so it needs fewer objections.
    rereview = any(e["kind"] == "bet_review" for e in b["events"])
    need_objs = pol["min_objections_rereview"] if rereview else pol["min_objections"]
    if len(objs) < need_objs:
        key = "min_objections_rereview" if rereview else "min_objections"
        die(f"give at least {need_objs} --objection, strongest first (policy.toml [bets] {key})")
    bad = nonvague(objs)
    if bad:
        die("these objections name no mechanism: " + "; ".join(repr(o) for o in bad)
            + ". Say what fails and why (at least five words), so the explorer can test it.")
    if not a.test:
        die("--test is required: a cheap test that would settle the strongest objection")
    used = len(b["rounds"])
    rec = {"kind": "bet_review", "bet": a.id, "by": a.by, "verdict": a.verdict, "p_fail": a.p_fail,
           "objections": objs, "test": a.test, "relied_on": a.relied_on or "", "report": a.report or "",
           "rounds_used": used}
    if a.verdict == "go":
        if not a.relied_on:
            die("a GO must say what evidence it relied on (--relied-on); without evidence the verdict is REVISE")
        earlier_go = any(e["kind"] == "bet_review" and e["verdict"] == "go" for e in b["events"])
        if used >= b["budget"] or earlier_go:
            if not a.extend:
                die("the budget is spent or a GO was already given: a further GO is an extension. Give --extend N "
                    "and grant it only if the milestone is met.")
            rec["granted_until"] = used + a.extend
        else:
            rec["granted_until"] = b["budget"] + (a.extend or 0)
    if a.report and not (root / a.report).exists():
        die(f"report not found: {a.report}")
    r = st.append(log_path(root), rec)
    print(f"review #{r['seq']} on {a.id}: {a.verdict.upper()}")
    ok, why, need = allowance(load(root)[0][a.id], pol)
    print(f"now: {why}" + (f"; next: {need}" if need else ""))


def cmd_respond(a, root):
    bets, _ = load(root)
    b = need_bet(bets, a.id)
    if a.action not in ACTIONS:
        die(f"--action must be one of {ACTIONS}")
    reviews = [e for e in b["events"] if e["kind"] == "bet_review"]
    if not reviews:
        die("nothing to respond to: the red team has not reviewed this bet")
    last = reviews[-1]
    if last["verdict"] == "go":
        die("the last verdict is GO: there is nothing to answer, just work")
    rec = {"kind": "bet_response", "bet": a.id, "action": a.action, "text": a.text}
    if a.action == "revise":
        changed = {k: v for k, v in (("plan", a.plan), ("budget", a.budget), ("kill_if", a.kill_if),
                                     ("milestone", a.milestone), ("mechanism", a.why_it_could_work)) if v}
        if not changed:
            die("a revision must change something: give --plan, --budget, --kill-if, --milestone or --why-it-could-work")
        if last["verdict"] == "kill":
            mech = (a.why_it_could_work or "").strip()
            if len(mech.split()) < MIN_MECHANISM_WORDS:
                die("after a KILL, a revision needs a new --why-it-could-work that answers the strongest objection "
                    "with mathematics (at least 12 words). Without one, drop the bet")
        rec.update(changed)
    st.append(log_path(root), rec)
    print(f"{a.id}: {a.action}")
    if a.action == "drop":
        print(f"next: `bets.py close {a.id} --outcome dropped --why ... --lesson ...`")


def _close(root, bid, outcome, why, lesson, evidence="", revive_if="", fired=""):
    if not (why and lesson):
        die("--why (the mechanism) and --lesson are required")
    if outcome == "paid" and not evidence:
        die("a paid bet needs --evidence (a claim id, attempt id or file)")
    if outcome in ("killed", "parked") and not revive_if:
        print("hint: a --revive-if tells a later session when this path is worth another look")
    rec = {"kind": "bet_close", "bet": bid, "outcome": outcome, "why": why, "lesson": lesson,
           "evidence": evidence, "revive_if": revive_if}
    if fired:
        rec["fired"] = fired
    st.append(log_path(root), rec)
    print(f"{bid} closed: {outcome}")


def cmd_kill(a, root):
    bets, _ = load(root)
    need_bet(bets, a.id)
    _close(root, a.id, "killed", a.why, a.lesson, revive_if=a.revive_if or "", fired=a.fired)


def cmd_close(a, root):
    bets, _ = load(root)
    need_bet(bets, a.id)
    if a.outcome not in OUTCOMES:
        die(f"--outcome must be one of {OUTCOMES}")
    _close(root, a.id, a.outcome, a.why, a.lesson, a.evidence or "", a.revive_if or "")


def cmd_extend(a, root):
    bets, _ = load(root)
    need_bet(bets, a.id)
    if not a.by.startswith("human:"):
        die("only the human extends past the hard cap: --by human:<name>")
    if a.rounds < 1 or not a.reason:
        die("--rounds (at least 1) and --reason are required")
    st.append(log_path(root), {"kind": "bet_extend", "bet": a.id, "by": a.by, "rounds": a.rounds, "reason": a.reason})
    print(f"{a.id}: cap raised by {a.rounds}")


def cmd_allow(a, root):
    bets, _ = load(root)
    if a.id not in bets:
        die(f"no bet {a.id}")
    ok, why, need = allowance(bets[a.id], policy(root))
    print(("yes: " if ok else "no: ") + why + (f". Next: {need}" if need else ""))
    return 0 if ok else 2


def exploration_warning(root, pol):
    rounds = [e for e in st.read(log_path(root)) if e["kind"] == "round_open"]
    w = pol["exploration_window"]
    last = rounds[-w:]
    if len(last) == w and len({r.get("bet") or "" for r in last}) == 1 and last[0].get("bet"):
        return (f"the last {w} rounds were all on {last[0]['bet']}. Before the next round, write in its --hypothesis "
                "what these rounds established and why this line is still the best use of time. Switching to an "
                "untried approach is not required; continuing without a reason is not allowed.")
    return ""


def probes_on_step(root, step):
    """Probes (rounds without --bet) on a step since the step opened or since an attempt on it last worked.

    A worked attempt resets the count: the limit is on trial and error that keeps failing, not on steady work."""
    n = 0
    for e in st.read(log_path(root)):
        if e["kind"] == "step_open" and e.get("id") == step:
            n = 0
        elif e["kind"] == "round_open" and e["id"].startswith(step + ".") and not e.get("bet"):
            n += 1
        elif e["kind"] == "attempt" and e.get("id", "").startswith(step + ".") and e.get("result") == "worked":
            n = 0
    return n


def probe_allowance(root, step):
    pol = policy(root)
    cap = int(pol.get("max_probes_per_step", 4) or 0)
    used = probes_on_step(root, step)
    if cap and used >= cap:
        return False, (f"{used} probes in a row on {step} with no attempt that worked (max_probes_per_step = {cap}). "
                       "More work on this step "
                       "needs a bet that says why it could work (`bets.py open ... --why-it-could-work ...`), "
                       "or step back: write what the probes showed and ask the human")
    return True, f"probe {used + 1} of {cap}" if cap else "probe"


def cmd_status(a, root):
    bets, order = load(root)
    pol = policy(root)
    ids = [a.id] if a.id else order
    if not ids:
        print("no bets yet")
    for bid in ids:
        if bid not in bets:
            die(f"no bet {bid}")
        b = bets[bid]
        reviews = [e for e in b["events"] if e["kind"] == "bet_review"]
        verdict = reviews[-1]["verdict"].upper() if reviews else "not reviewed"
        ok, why, need = allowance(b, pol)
        state = f"closed ({b['close']['outcome']})" if b["close"] else ("may continue" if ok else "blocked")
        print(f"{bid} {b['open']['title']}: {len(b['rounds'])}/{b['budget']} rounds, p={b['open']['p']}, "
              f"last verdict {verdict}, {state}")
        print(f"    {why}" + (f"; next: {need}" if need else ""))
        if not b["close"]:
            print(f"    kill if: {' | '.join(b['kill_if'])}")
    w = exploration_warning(root, pol)
    if w:
        print("warn ", w)
    return 0


def calibration(root):
    bets, _ = load(root)
    done = [b for b in bets.values() if b["close"] and b["close"]["outcome"] != "dropped"]
    if not done:
        print("no closed bets yet")
        return 0
    paid = [b for b in done if b["close"]["outcome"] == "paid"]
    rate = len(paid) / len(done)
    mean_p = sum(b["open"]["p"] for b in done) / len(done)
    print(f"{len(done)} closed bets, {len(paid)} paid ({rate:.0%}); the explorer's mean p at opening was {mean_p:.2f}")
    if mean_p - rate > 0.25 and len(done) >= 3:
        print("explorer: optimistic. Set tighter kill criteria and smaller budgets on the next bets.")
    elif rate - mean_p > 0.25 and len(done) >= 3:
        print("explorer: pessimistic. Bets you doubted delivered; your stated reasons were better than your p.")
    first = [(b, next(e for e in b["events"] if e["kind"] == "bet_review")) for b in done
             if any(e["kind"] == "bet_review" for e in b["events"])]
    if first:
        mean_fail = sum(r["p_fail"] for _, r in first) / len(first)
        killed_then_paid = [b for b in paid if any(e["kind"] == "bet_review" and e["verdict"] == "kill"
                                                   for e in b["events"])]
        go_failed = [b for b, r in first if r["verdict"] == "go" and b["close"]["outcome"] != "paid"]
        kills = sum(1 for b, _ in first if any(e["kind"] == "bet_review" and e["verdict"] == "kill"
                                               for e in b["events"]))
        print(f"red team: mean p-fail at first review {mean_fail:.2f}; {len(killed_then_paid)} bet(s) it voted "
              f"KILL paid off after a revision with a new reason; {len(go_failed)} bet(s) it passed at first review failed")
        if kills and len(killed_then_paid) >= 2 and len(killed_then_paid) / kills >= 0.3:
            print("red team: too harsh. Bets it killed often paid off after a revision; it should name a decisive "
                  "test, not a feeling.")
        gos = sum(1 for _, r in first if r["verdict"] == "go")
        if gos >= 2 and len(go_failed) / gos >= 0.7:
            print("red team: too soft. Most bets it passed failed; it should demand evidence before a GO.")
    return 0


def check(root):
    bets, _ = load(root)
    pol = policy(root)
    errs, warns = [], []
    for bid, b in bets.items():
        if b["close"]:
            continue
        ok, why, need = allowance(b, pol)
        if not ok:
            warns.append(f"{bid} is open but blocked: {why}; {need}")
        for e in b["events"]:
            if e["kind"] == "bet_review" and e.get("report") and not (root / e["report"]).exists():
                errs.append(f"{bid}: red-team report {e['report']} is missing")
    w = exploration_warning(root, pol)
    if w:
        warns.append(w)
    for e in errs:
        print("ERROR", e)
    for w in warns:
        print("warn ", w)
    print(f"{len(bets)} bets, {len(errs)} errors, {len(warns)} warnings")
    return 1 if errs else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("open"); o.add_argument("id"); o.add_argument("--title", required=True)
    o.add_argument("--plan", required=True); o.add_argument("--deliver", required=True)
    o.add_argument("--upside", default=""); o.add_argument("--p", type=float, required=True)
    o.add_argument("--why-it-could-work", "--mechanism", dest="why_it_could_work")
    o.add_argument("--budget", type=int, required=True); o.add_argument("--kill-if", action="append")
    o.add_argument("--milestone", required=True); o.add_argument("--author", default="explorer")
    r = sub.add_parser("review"); r.add_argument("id"); r.add_argument("--by", required=True)
    r.add_argument("--verdict", required=True); r.add_argument("--p-fail", type=float, required=True)
    r.add_argument("--objection", action="append"); r.add_argument("--test")
    r.add_argument("--relied-on"); r.add_argument("--extend", type=int); r.add_argument("--report")
    s = sub.add_parser("respond"); s.add_argument("id"); s.add_argument("--action", required=True)
    s.add_argument("--text", required=True); s.add_argument("--plan"); s.add_argument("--budget", type=int)
    s.add_argument("--kill-if", action="append"); s.add_argument("--milestone")
    s.add_argument("--why-it-could-work", "--mechanism", dest="why_it_could_work")
    k = sub.add_parser("kill"); k.add_argument("id"); k.add_argument("--fired", required=True)
    k.add_argument("--why", required=True); k.add_argument("--lesson", required=True); k.add_argument("--revive-if")
    c = sub.add_parser("close"); c.add_argument("id"); c.add_argument("--outcome", required=True)
    c.add_argument("--why", required=True); c.add_argument("--lesson", required=True)
    c.add_argument("--evidence"); c.add_argument("--revive-if")
    x = sub.add_parser("extend"); x.add_argument("id"); x.add_argument("--by", required=True)
    x.add_argument("--rounds", type=int, required=True); x.add_argument("--reason", required=True)
    al = sub.add_parser("allow"); al.add_argument("id")
    ss = sub.add_parser("status"); ss.add_argument("id", nargs="?")
    sub.add_parser("calibration"); sub.add_parser("check")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else st.find_root()
    return {"open": cmd_open, "review": cmd_review, "respond": cmd_respond, "kill": cmd_kill, "close": cmd_close,
            "extend": cmd_extend, "allow": cmd_allow, "status": cmd_status,
            "calibration": lambda a, r: calibration(r), "check": lambda a, r: check(r)}[a.cmd](a, root)


if __name__ == "__main__":
    sys.exit(main() or 0)
