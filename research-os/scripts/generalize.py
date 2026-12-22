#!/usr/bin/env python3
"""Turn many small results into few general ones, so later work reuses them instead of redoing them.

The agents that prove things tend to stop at the instance in front of them: one lemma for n = 3, another
for n = 4, a third for characteristic 2, each proved again from scratch with the most laborious method.
This script finds those families and keeps a record of the synthesis work that lifts them into one
statement. The synthesis is done by the synthesizer (the methodology team, `.claude/agents/synthesizer.md`),
not by the agents doing the small proofs.

    generalize.py candidates [--min 3]     # families of similar claims with no general claim covering them,
                                           # and methods that were run again and again
    generalize.py status                   # general claims, what they cover, which instances still stand alone
    generalize.py review --by synthesizer-<session> --report ideas/synthesis/SR003.md \
                         --proposed C020,C021 [--none-because "..."]   # record a synthesis review
    generalize.py due                      # exit 0 and print a reminder when a review is due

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

DEFAULTS = {"review_every": 4, "min_family": 3, "similarity": 0.5, "repeat_method": 3}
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


def method_repeats(events, n):
    by = {}
    for e in events:
        if e["kind"] == "attempt":
            key = " ".join(shape(e.get("method", ""))[:12])
            by.setdefault(key, []).append(e["id"])
    return [(k, v) for k, v in by.items() if k and len(v) >= n and len({i.rsplit(".", 1)[0] for i in v}) >= 2]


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
    reps = method_repeats(events, pol["repeat_method"])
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


def found(root):
    """(uncovered families, repeated methods): what a synthesis review would have to work on."""
    pol = policy(root)
    C, events = load(root)
    cov = covered(C)
    pool = [(c["id"], shape(c["statement"])) for c in C.values()
            if c["type"] not in ("literature", "numerical") and c["status"] not in ("refuted", "retracted")
            and not c.get("generalizes")]
    fams = [f for f in families(pool, pol["similarity"], pol["min_family"]) if not all(x in cov for x in f)]
    return fams, method_repeats(events, pol["repeat_method"])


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
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else st.find_root()
    return {"candidates": cmd_candidates, "status": cmd_status, "review": cmd_review, "due": cmd_due}[a.cmd](a, root)


if __name__ == "__main__":
    sys.exit(main())
