#!/usr/bin/env python3
"""Turn many small results into few general ones, so later work reuses them instead of redoing them.

The agents that prove things tend to stop at the instance in front of them: one lemma for n = 3, another
for n = 4, a third for characteristic 2, each proved again from scratch with the most laborious method.
This script finds those families and keeps two records. Induction is done by the agent doing the work, at
once: when one method (same --pattern, or a similar --method text, in one round or several) is used a third
time, `rlog.py` asks for one short induction card and `round close` waits for it. Synthesis is the milestone
pass of the synthesizer (`.claude/agents/synthesizer.md`) across all results.

    generalize.py candidates [--min 3]     # families of similar claims with no general claim covering them,
                                           # and methods that were run again and again
    generalize.py status                   # general claims, what they cover, which instances still stand alone
    generalize.py review --by synthesizer-<session> --report ideas/synthesis/SR003.md \
                         --proposed C020,C021 [--none-because "..."]   # record a synthesis review
    generalize.py due                      # exit 0 and print a reminder when a review is due
    generalize.py induce --members S03.R01.A2,S03.R02.A1,S04.R01.A3 --name "rank drop under restriction" \
        --common "..." --varies "..." --general "..." --known "closest known general theorem, or the search" \
        --check "cheap test of the general form" --result pass|fail|untested [--claim C020] \
        [--when "..." --steps "..."]       # one induction card; --steps also files a method template
    generalize.py induce --members ... --skip "why these share no useful common form (8 words or more)"

A general claim is an ordinary ledger claim added with `ledger.py add ... --generalizes C003,C007,C012`;
an instance proved from it is added with `--instance-of C020`. The gate is unchanged: a generalization is a
conjecture until it is proved and promoted like any other claim. Policy: policy.toml [generalize].
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

DEFAULTS = {"review_every": 6, "min_family": 3, "similarity": 0.5, "repeat_method": 3,
            "induce_at": 3, "method_similarity": 0.6, "min_method_words": 3}
STOP = set("a an the of for and or in on to is are be with that this each every all any by as at from it its "
           "if then there exists has have no not over under than".split())


def policy(root):
    try:
        import tomllib
        got = tomllib.loads((root / "policy.toml").read_text(encoding="utf-8")).get("generalize", {})
    except Exception:
        got = {}
    return {**DEFAULTS, **got}


def shape(text):
    """Statement with its parameters erased: numbers -> N, one-letter names -> V."""
    t = text.lower()
    t = re.sub(r"\d+(\.\d+)?", " N ", t)
    t = re.sub(r"(?<![a-z])[a-z](?![a-z])", " V ", t)
    toks = [w for w in re.findall(r"[a-z]+|N|V|[=<>≤≥≠]+", t) if w not in STOP]
    return toks


def jaccard(a, b):
    A, B = set(a), set(b)
    return len(A & B) / max(1, len(A | B))


def families(items, thr, min_size):
    """Single-linkage clusters of (id, tokens) by Jaccard >= thr."""
    ids = [i for i, _ in items]
    tok = dict(items)
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if jaccard(tok[a], tok[b]) >= thr:
                parent[find(a)] = find(b)
    groups = {}
    for i in ids:
        groups.setdefault(find(i), []).append(i)
    return [sorted(g) for g in groups.values() if len(g) >= min_size]


def covered(C):
    cov = {}
    for c in C.values():
        for x in c.get("generalizes", []):
            cov.setdefault(x, []).append(c["id"])
        if c.get("instance_of"):
            cov.setdefault(c["id"], []).append(c["instance_of"])
    return cov


def load(root):
    import ledger
    return ledger.claims(root), st.read(root / "log" / "events.jsonl")


def _pattern(e):
    return " ".join(re.findall(r"\w+", (e.get("pattern") or "").lower()))


def method_groups(events, pol):
    """Attempts that used one method: the same --pattern, or --method texts alike once parameters are erased
    (Jaccard >= method_similarity on at least min_method_words words). Inside one round counts too."""
    att = [e for e in events if e["kind"] == "attempt"]
    named, loose = {}, []
    for e in att:
        if _pattern(e):
            named.setdefault(_pattern(e), []).append(e["id"])
        elif len(set(shape(e.get("method", "")))) >= pol["min_method_words"]:
            loose.append((e["id"], shape(e["method"])))
    groups = [(k, v) for k, v in named.items()]
    for f in families(loose, pol["method_similarity"], 2):
        groups.append((" ".join(dict(loose)[f[0]][:8]), f))
    return groups


def inductions(events):
    return [e for e in events if e["kind"] == "induction"]


def induction_due(root, events=None, claims=None):
    """[(name, ids)] for every method used induce_at times, and every family of claims of one shape, that no
    induction card (or general claim) covers yet. Once a card covers some members, later uses reuse it."""
    pol = policy(root)
    if events is None or claims is None:
        claims, events = load(root)
    done = {x for e in inductions(events) for x in e.get("members", [])}
    names = {_pattern({"pattern": e.get("name")}) for e in inductions(events)}
    out = []
    for name, ids in method_groups(events, pol):
        if name in names or any(x in done for x in ids):   # inducted once: later uses reuse its card
            continue
        if len(ids) >= pol["induce_at"]:
            out.append((name, ids))
    cov = covered(claims)
    pool = [(c["id"], shape(c["statement"])) for c in claims.values()
            if c["type"] not in ("literature", "numerical") and c["status"] not in ("refuted", "retracted")
            and not c.get("generalizes")]
    for f in families(pool, pol["similarity"], pol["min_family"]):
        left = [x for x in f if x not in cov]
        if len(left) >= pol["min_family"] and not any(x in done for x in f):
            out.append(("claims " + ",".join(f[:3]), left))
    return out


def method_repeats(events, n, pol=None):
    pol = {**DEFAULTS, **(pol or {})}
    return [(k, v) for k, v in method_groups(events, pol) if len(v) >= n]


def attempt_note(root, aid):
    """One line after `rlog.py attempt`: the second use of a method, or an induction that is now due."""
    pol = policy(root)
    C, events = load(root)
    for name, left in induction_due(root, events, C):
        if aid in left:
            return (f"INDUCTION due: '{name}' used {len(left)} times ({', '.join(left[:6])}). Before the next use, "
                    "one short card: `generalize.py induce --members " + ",".join(left) + " --name ... --common ... "
                    "--varies ... --general ... --known ... --check ... --result ...` (or --skip with a reason). "
                    "references/generalization.md §1. `round close` waits for it.")
    for name, ids in method_groups(events, pol):
        if aid in ids and len(ids) == pol["induce_at"] - 1:
            other = [x for x in ids if x != aid]
            return (f"note: same method as {', '.join(other)}. Write in --lesson what differs between them; "
                    f"use #{pol['induce_at']} asks for an induction card.")
    return ""


def cmd_candidates(a, root):
    pol = policy(root)
    C, events = load(root)
    cov = covered(C)
    pool = [(c["id"], shape(c["statement"])) for c in C.values()
            if c["type"] not in ("literature", "numerical") and c["status"] not in ("refuted", "retracted")
            and not c.get("generalizes")]
    fams = families(pool, pol["similarity"], a.min or pol["min_family"])
    open_f = [f for f in fams if not all(x in cov for x in f)]
    for f in open_f:
        print(f"FAMILY {', '.join(f)}: {len(f)} claims of the same shape and no general claim covers them")
        for x in f:
            print(f"    {x} [{C[x]['status']}] {C[x]['statement'][:90]}")
        print("    try: state the common pattern with the varying part as a parameter, then "
              f"`ledger.py add C### --type lemma --generalizes {','.join(f)} --statement ...`")
    reps = method_repeats(events, pol["repeat_method"], pol)
    for name, left in induction_due(root, events, C):
        print(f"INDUCTION due: '{name}' ({', '.join(left[:6])}): `generalize.py induce --members {','.join(left)} ...`")
    for k, ids in reps:
        print(f"REPEATED METHOD in {len(ids)} attempts ({', '.join(ids[:6])}{'...' if len(ids) > 6 else ''}): "
              f"'{k}'. Write it once as a lemma or a tool (kb.py add method) and cite it")
    if not open_f and not reps:
        print("no uncovered family and no repeated method")
    return 0


def cmd_status(a, root):
    C, _ = load(root)
    gens = [c for c in C.values() if c.get("generalizes")]
    if not gens:
        print("no general claims yet")
    for g in gens:
        print(f"{g['id']} [{g['status']}] covers {', '.join(g['generalizes'])}: {g['statement'][:90]}")
        if g["status"] == "verified":
            loose = [x for x in g["generalizes"] if C[x]["status"] != "verified"]
            if loose:
                print(f"    instances not yet re-derived from {g['id']}: {', '.join(loose)} "
                      f"(each is now a corollary: one line citing {g['id']})")
    inst = [c for c in C.values() if c.get("instance_of")]
    for c in inst:
        print(f"{c['id']} is an instance of {c['instance_of']}")
    _, events = load(root)
    for e in inductions(events):
        if e.get("skip"):
            continue
        c = C.get(e.get("claim") or "")
        tail = f" -> {c['id']} [{c['status']}]" if c else (" -> method template" if e.get("method") else "")
        print(f"{e['id']} {e['name']}: check {e['result']}{tail}; known: {e['known'][:70]}")
        if c and c["status"] not in ("verified", "refuted", "retracted"):
            print(f"    universal candidate {c['id']}: prove it, or break it just outside {', '.join(e['members'][:3])}")
    return 0


def reviews(events):
    return [e for e in events if e["kind"] == "synthesis_review"]


def rounds_since_review(events):
    last = max([e["seq"] for e in reviews(events)] + [0])
    return sum(1 for e in events if e["kind"] == "round_close" and e["seq"] > last)


def cmd_review(a, root):
    if not a.by.startswith("synthesizer"):
        sys.exit("generalize: a synthesis review is done by the synthesizer (a separate session named "
                 "synthesizer-<id>), not by an agent doing the small proofs")
    if not (root / a.report).exists():
        sys.exit(f"generalize: report {a.report} not found")
    C, _ = load(root)
    prop = [x for x in (a.proposed or "").split(",") if x]
    for x in prop:
        if x not in C or not C[x].get("generalizes"):
            sys.exit(f"generalize: {x} is not a ledger claim added with --generalizes")
    if not prop and not (a.none_because and len(a.none_because.split()) >= 8):
        sys.exit("generalize: propose at least one general claim, or say in --none-because (8 words or more) "
                 "why the current families have no useful common form")
    st.append(root / "log" / "events.jsonl", {"kind": "synthesis_review", "by": a.by, "report": a.report,
                                              "proposed": prop, "none_because": a.none_because or ""})
    print(f"synthesis review recorded ({len(prop)} general claim(s) proposed)")
    return 0


def cmd_induce(a, root):
    C, events = load(root)
    ids = {e.get("id") for e in events if e.get("id")} | set(C)
    mem = [x for x in a.members.split(",") if x]
    bad = [x for x in mem if x not in ids]
    if len(mem) < 2 or bad:
        sys.exit(f"generalize: --members needs two or more attempt or claim ids ({', '.join(bad) or 'too few'})")
    n = 1 + len(inductions(events))
    rec = {"kind": "induction", "id": f"I{n:03d}", "members": mem, "name": a.name or ""}
    if a.skip:
        if len(a.skip.split()) < 8:
            sys.exit("generalize: --skip needs a reason of 8 words or more: why these share no useful common form")
        rec["skip"] = a.skip
    else:
        miss = [f"--{k}" for k in ("name", "common", "varies", "general", "known", "check", "result") if not getattr(a, k)]
        if miss:
            sys.exit("generalize: an induction card needs " + ", ".join(miss))
        if len(a.known.split()) < 4:
            sys.exit("generalize: --known: name the closest known general theorem with its source, or the search "
                     "that found none (kb.py prior, a literature query). A known theorem makes the family a corollary")
        if a.claim and a.claim not in C:
            sys.exit(f"generalize: {a.claim} is not in the ledger: `ledger.py add {a.claim} --type lemma "
                     f"--generalizes ...` first")
        if bool(a.when) != bool(a.steps):
            sys.exit("generalize: a method template needs both --when and --steps")
        rec.update(common=a.common, varies=a.varies, general=a.general, known=a.known, check=a.check,
                   result=a.result, claim=a.claim or "", method=bool(a.steps))
    st.append(root / "log" / "events.jsonl", rec)
    if a.steps:
        m = 1 + sum(1 for e in events if e["kind"] == "method")
        st.append(root / "log" / "events.jsonl", {"kind": "method", "id": f"M{m:03d}", "from": rec["id"],
                                                  "name": a.name, "when": a.when, "steps": a.steps,
                                                  "limits": a.limits or ""})
    card = root / "ideas" / "induction" / f"{rec['id']}.md"
    card.parent.mkdir(parents=True, exist_ok=True)
    body = [f"# {rec['id']} {rec['name']}", "", "Members: " + ", ".join(mem), ""]
    body += [f"Skipped: {a.skip}"] if a.skip else [
        f"- Common: {a.common}", f"- Varies: {a.varies}", f"- General form: {a.general}", f"- Known: {a.known}",
        f"- Check ({a.result}): {a.check}"] + ([f"- Claim: {a.claim}"] if a.claim else []) + (
        [f"- Method: when {a.when}; steps {a.steps}"] if a.steps else [])
    card.write_text("\n".join(body) + "\n", encoding="utf-8")
    print(f"{rec['id']} recorded ({card.relative_to(root)})")
    if not a.skip and a.result == "fail":
        print("the general form failed its check: narrow it (the failure says how) and record a new card")
    if not a.skip and not a.claim and not a.steps:
        print("hint: a general statement goes into the ledger (`ledger.py add C### --type lemma --generalizes ...`),"
              " a general method into a template (--when, --steps)")
    return 0


def found(root):
    """(uncovered families, repeated methods no induction card covers): what a synthesis review would work on."""
    pol = policy(root)
    C, events = load(root)
    cov = covered(C)
    pool = [(c["id"], shape(c["statement"])) for c in C.values()
            if c["type"] not in ("literature", "numerical") and c["status"] not in ("refuted", "retracted")
            and not c.get("generalizes")]
    fams = [f for f in families(pool, pol["similarity"], pol["min_family"]) if not all(x in cov for x in f)]
    done = {x for e in inductions(events) for x in e.get("members", [])}
    return fams, [(k, ids) for k, ids in method_repeats(events, pol["repeat_method"], pol)
                  if not any(x in done for x in ids)]


def due(root):
    """A synthesis review is due when enough rounds have closed AND there is something to generalize.
    With no uncovered family and no repeated method the review would only re-read the same results."""
    pol = policy(root)
    _, events = load(root)
    n = rounds_since_review(events)
    if n < pol["review_every"]:
        return False, n
    fams, reps = found(root)
    return bool(fams or reps), n


def cmd_due(a, root):
    is_due, n = due(root)
    if is_due:
        print(f"synthesis: {n} rounds closed since the last synthesis review. Hand `generalize.py candidates` "
              "and results/ to the synthesizer subagent (.claude/agents/synthesizer.md).")
        return 0
    print(f"synthesis: not due ({n} rounds since the last review"
          + (", nothing new to generalize)" if n >= policy(root)["review_every"] else ")"))
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("candidates"); c.add_argument("--min", type=int)
    sub.add_parser("status")
    r = sub.add_parser("review"); r.add_argument("--by", required=True); r.add_argument("--report", required=True)
    r.add_argument("--proposed"); r.add_argument("--none-because")
    sub.add_parser("due")
    i = sub.add_parser("induce"); i.add_argument("--members", required=True); i.add_argument("--name")
    for k in ("common", "varies", "general", "known", "check", "claim", "when", "steps", "limits", "skip"):
        i.add_argument(f"--{k}")
    i.add_argument("--result", choices=["pass", "fail", "untested"])
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else st.find_root()
    return {"candidates": cmd_candidates, "status": cmd_status, "review": cmd_review, "due": cmd_due,
            "induce": cmd_induce}[a.cmd](a, root)


if __name__ == "__main__":
    sys.exit(main())
