#!/usr/bin/env python3
"""Count the fresh-context review sessions one sample project needs, under the old review rules and the new.

The sample project (fixed below) has 24 rounds in 4 steps, 3 bets, 9 lemmas, 3 theorems that use 3 lemmas
each, 2 computations, 3 fix cycles (one claim that does not converge), 2 own findings for the methodology, a
plan and a paper. The bet reviews are counted by running the real gate (`bets.allowance`) round by round with
the old and the new `[bets]` settings. The other counts follow from the claim types each policy requires and
from the review cadences. Run: python extras/research-os/examples/review-load/measure.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research-os" / "scripts"))
import bets  # noqa: E402

OLD = {"bets": {**bets.DEFAULTS, "free_rounds": 1, "min_objections_rereview": 3},
       "consolidate_every": 3, "review_every": 4, "content_gated": False, "bundle": False, "merge_types": [],
       "max_fix_rounds": None}
NEW = {"bets": {**bets.DEFAULTS}, "consolidate_every": 6, "review_every": 6, "content_gated": True,
       "bundle": True, "merge_types": ["lemma", "computation"], "max_fix_rounds": 2}

# ---- the sample project
ROUNDS = 24
BETS = [  # rounds the explorer wants on the bet, and the red team's verdicts in order
    {"id": "B1", "budget": 4, "want": 6, "verdicts": ["go", "go"]},
    {"id": "B2", "budget": 4, "want": 6, "verdicts": ["revise", "go", "go"]},
    {"id": "B3", "budget": 4, "want": 5, "verdicts": ["kill", "kill"]},
]
THEOREMS = {"T1": ["L1", "L2", "L3"], "T2": ["L4", "L5", "L6"], "T3": ["L7", "L8", "L9"]}
COMPUTATIONS = ["K1", "K2"]
FIXES = {"L2": 1, "T2": 1, "L8": 5}   # rounds of fixes each claim needed before its report came back clean;
                                       # L8 never converges (in the old flow the loop ran 5 times)
FAMILY_FROM, FAMILY_COVERED_BY_SYNTHESIS = 10, True   # an uncovered family exists from round 10 until reviewed
REPEAT_FROM = 15                                       # a repeated method shows up from round 15
OWN_FINDINGS, PLAN_REVIEWS, PAPER_REVIEWS = 2, 1, 1


def bet_reviews(pol, spec):
    b = {"close": None, "rounds": [], "extra": 0, "events": [], "budget": spec["budget"],
         "open": {"author": "explorer"}}
    verdicts, n = list(spec["verdicts"]), 0
    for _ in range(100):
        if len(b["rounds"]) >= spec["want"]:
            break
        ok, why, need = bets.allowance(b, pol)
        if ok:
            r = {"kind": "round", "bet": spec["id"]}
            b["rounds"].append(r); b["events"].append(r)
            continue
        if "review" in need and verdicts:
            v = verdicts.pop(0); n += 1
            used = len(b["rounds"])
            ev = {"kind": "bet_review", "verdict": v}
            if v == "go":
                earlier = any(e["kind"] == "bet_review" and e["verdict"] == "go" for e in b["events"])
                ev["granted_until"] = used + 2 if (used >= b["budget"] or earlier) else b["budget"]
            b["events"].append(ev)
        elif "respond" in need:
            last = [e for e in b["events"] if e["kind"] == "bet_review"][-1]
            b["events"].append({"kind": "bet_response", "action": "probe" if last["verdict"] == "kill" else "revise"})
        else:
            break   # parked, closed or out of verdicts
    return n


def claim_reviews(pol):
    """Fresh sessions for blue team and independent review, first reviews only."""
    n = 0
    if not pol["bundle"]:
        for t, lemmas in THEOREMS.items():
            n += 2                      # the theorem: independent review + blue team
            n += 2 * len(lemmas)        # each lemma: independent review + blue team, promoted one at a time
        n += len(COMPUTATIONS)          # blue team on each computation
        return n
    for t, lemmas in THEOREMS.items():
        n += 1                          # one blue-team session for the theorem and its lemmas (lemmas: --also)
        n += 1                          # the theorem's separate independent review
    n += 1                              # both computations in one bundle
    return n


def fix_reviews(pol):
    cap = pol["max_fix_rounds"]
    return sum(k if cap is None else min(k, cap) for k in FIXES.values())


def cadence(every, gated, has_work):
    n, since = 0, 0
    last = 0
    for r in range(1, ROUNDS + 1):
        since += 1
        if since >= every and (not gated or has_work(r, last)):
            n += 1; since = 0; last = r
    return n


def synthesis(pol):
    def work(r, last):
        fam = r >= FAMILY_FROM and not (FAMILY_COVERED_BY_SYNTHESIS and last >= FAMILY_FROM)
        rep = r >= REPEAT_FROM and last < REPEAT_FROM
        return fam or rep
    return cadence(pol["review_every"], pol["content_gated"], work)


def curation(pol):
    return cadence(pol["consolidate_every"], True, lambda r, last: True)   # items are pending every round


def count(pol):
    rows = {
        "red team on bets": sum(bet_reviews(pol["bets"], s) for s in BETS),
        "blue team and independent review (first)": claim_reviews(pol),
        "blue-team re-reviews after fixes": fix_reviews(pol),
        "synthesizer": synthesis(pol),
        "librarian (curation)": curation(pol),
        "red team on plan, paper and methodology writes": PLAN_REVIEWS + PAPER_REVIEWS + OWN_FINDINGS,
    }
    rows["total"] = sum(rows.values())
    return rows


if __name__ == "__main__":
    o, n = count(OLD), count(NEW)
    w = max(map(len, o))
    print(f"{'review sessions in the sample project':<{w}}  before  after")
    for k in o:
        print(f"{k:<{w}}  {o[k]:>6}  {n[k]:>5}")
