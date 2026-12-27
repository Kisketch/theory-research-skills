#!/usr/bin/env python3
"""Look before you work: what is already known about a step, and is an own theorem new?

    survey.py step S03 --searched KS004,KS005 --verdict new|partly-known|known \
              --reuse "KT003 method on the quadratic field; adopt C012 as literature" [--known-in "Ref, Thm 2"] \
              [--still "why work on it although it is known"]
    survey.py step S04 --covered-by S03 --why "same question, n=4 instead of 3"
    survey.py step S05 --not-needed "computation on our own definitions only"
    survey.py novelty C012 --searched KS007,KS008 --verdict new|variant|known [--known-in "Ref, Thm 2"]
    survey.py status

`rlog.py round open` refuses a round of a step with no survey, and `ledger.py promote` refuses an own claim of a
type in `policy.toml [survey] novelty_types` with no novelty check for its current statement. A survey counts only
with `min_searches` recorded searches (`kb.py add search`) in different words, at least one of them outside the
project. Grades of sources and where to search: references/sources.md. Store: methodology/prior/surveys.jsonl.
"""
from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

VERDICTS = {"step": ("new", "partly-known", "known"), "novelty": ("new", "variant", "known")}
# a search counts as outside the project when its --where names a place like these
OUTSIDE = re.compile(r"arxiv|zbmath|mathscinet|math ?reviews|scholar|semantic|openalex|crossref|mathlib|\bafp\b|"
                     r"isabelle|coq|oeis|lmfdb|mathoverflow|stackexchange|google|bing|web|journal|library|"
                     r"book|survey|https?://|doi", re.I)


def die(msg):
    sys.exit(f"survey: {msg}")


def find_root(start: Path) -> Path:
    for d in (start, *start.parents):
        if (d / "RESEARCH.md").exists():
            return d
    die("no RESEARCH.md here or above: run in the project")


def spath(root):
    return root / "methodology" / "prior" / "surveys.jsonl"


def cfg(root) -> dict:
    try:
        pol = tomllib.loads((root / "policy.toml").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    return pol.get("survey", {})


def records(root):
    steps, novelty = {}, {}
    for r in st.read(spath(root)):
        (steps if r["kind"] == "step" else novelty)[r["id"]] = r
    return steps, novelty


def searches(root, ids):
    import kb
    E, _, _ = kb.entries(kb.kpath(root))
    out = []
    for i in ids:
        e = E.get(i)
        if not e or e["type"] != "search":
            die(f"{i} is not a recorded search: record each with `kb.py add search --query ... --where ... --found ...`")
        if e["retired"]:
            die(f"{i} is retired")
        out.append(e)
    return out


def check_searches(root, ids):
    n = int(cfg(root).get("min_searches", 2))
    es = searches(root, ids)
    words = {re.sub(r"\W+", " ", e["query"].lower()).strip() for e in es}
    if len(words) < n:
        die(f"{len(words)} search(es) in different words; at least {n}: say it in other words too (the name of the "
            "object, an equivalent formulation, the method, the names of the people who work on it)")
    if not any(OUTSIDE.search(e["where"]) for e in es):
        die("every search stayed inside the project: search at least one place outside it (arXiv, zbMATH or "
            "MathSciNet, Google Scholar or Semantic Scholar, Mathlib, OEIS, ...; references/sources.md §1)")


def gate_step(root, step):
    """(ok, why): may a round of this step start?"""
    c = cfg(root)
    if not c.get("gate", False):
        return True, ""
    steps, _ = records(root)
    r = steps.get(step)
    if not r:
        return False, (f"{step} has no survey. Look first for what is already known: `kb.py prior <words>`; search "
                       f"at least {c.get('min_searches', 2)} times in different words, at least once outside the "
                       "project, and record each search with `kb.py add search`; grade what you find "
                       f"(references/sources.md); then `survey.py step {step} --searched KS..,KS.. --verdict "
                       "new|partly-known|known --reuse \"methods and results to take over\"`. A step that only "
                       f"computes on the project's own definitions: `survey.py step {step} --not-needed \"why\"`")
    if r.get("verdict") == "known" and not r.get("still"):
        return False, (f"{step}: the survey found it known ({r.get('known_in')}). Take the result over as a "
                       "`literature` claim and re-scope or close the step; to work on it anyway (another proof, "
                       f"a formalization) record why: `survey.py step {step} ... --still \"why\"`")
    return True, ""


def step_line(root, step) -> str:
    r = records(root)[0].get(step)
    if not r:
        return ""
    if r.get("not_needed"):
        return f"survey {step}: not needed ({r['not_needed']})"
    if r.get("covered_by"):
        return f"survey {step}: covered by {r['covered_by']}"
    return f"survey {step}: {r['verdict']}; reuse first: {r.get('reuse', '')}"


def novelty_reasons(root, c) -> list[str]:
    """Reasons ledger.gate adds for an own claim whose novelty was not checked."""
    if c.get("type") not in cfg(root).get("novelty_types", []):
        return []
    r = records(root)[1].get(c["id"])
    if not r or r.get("shash") != c.get("shash"):
        return [f"no novelty check for the current statement of {c['id']}: search whether it is already known, "
                f"then `survey.py novelty {c['id']} --searched KS..,KS.. --verdict new|variant|known`"]
    if r["verdict"] == "known":
        return [f"{c['id']} is already known ({r['known_in']}): register it as a `literature` claim and cite it"]
    return []


def cmd_step(a, root):
    import rlog
    steps, _ = rlog.state(st.read(root / "log" / "events.jsonl"))[:2]
    if a.id not in steps:
        die(f"no step {a.id}")
    rec = {"kind": "step", "id": a.id}
    if a.not_needed:
        rec["not_needed"] = a.not_needed
    elif a.covered_by:
        if a.covered_by not in records(root)[0]:
            die(f"{a.covered_by} has no survey of its own")
        if not a.why:
            die("--why: how the earlier survey covers this step")
        rec.update(covered_by=a.covered_by, why=a.why)
    else:
        if not a.searched or not a.verdict:
            die("--searched KS..,KS.. and --verdict are required (or --covered-by / --not-needed)")
        if a.verdict not in VERDICTS["step"]:
            die(f"--verdict: one of {', '.join(VERDICTS['step'])}")
        ids = [x for x in a.searched.split(",") if x]
        check_searches(root, ids)
        if not a.reuse:
            die("--reuse: the methods to try first and the results to take over (as `literature` claims), or "
                "\"none: <why nothing applies>\"")
        if a.verdict != "new" and not a.known_in:
            die("--known-in: the source (with theorem number) that has it")
        rec.update(searched=ids, verdict=a.verdict, reuse=a.reuse, known_in=a.known_in or "", still=a.still or "")
    st.append(spath(root), rec)
    print(step_line(root, a.id))
    if a.verdict == "known" and not a.still:
        print(gate_step(root, a.id)[1])


def cmd_novelty(a, root):
    import ledger
    C = ledger.claims(root)
    if a.id not in C:
        die(f"no claim {a.id}")
    if a.verdict not in VERDICTS["novelty"]:
        die(f"--verdict: one of {', '.join(VERDICTS['novelty'])}")
    ids = [x for x in a.searched.split(",") if x]
    check_searches(root, ids)
    if a.verdict != "new" and not a.known_in:
        die("--known-in: the source (with theorem number) that has it or something close")
    st.append(spath(root), {"kind": "novelty", "id": a.id, "shash": C[a.id]["shash"], "searched": ids,
                            "verdict": a.verdict, "known_in": a.known_in or ""})
    print(f"novelty {a.id}: {a.verdict}" + (f" ({a.known_in})" if a.known_in else ""))
    if a.verdict == "variant":
        print("cite it where the claim is stated, and say what this claim adds")


def cmd_status(a, root):
    import rlog
    steps, _ = rlog.state(st.read(root / "log" / "events.jsonl"))[:2]
    S, N = records(root)
    for s, v in steps.items():
        if v["close"] is None:
            print(step_line(root, s) or f"survey {s}: MISSING (rlog.py round open refuses)")
    skipped = [s for s, r in S.items() if r.get("not_needed")]
    print(f"surveys: {len(S)} step(s) ({len(skipped)} not needed), novelty checks: {len(N)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("step"); s.add_argument("id")
    for f in ("--searched", "--verdict", "--reuse", "--known-in", "--still", "--covered-by", "--why", "--not-needed"):
        s.add_argument(f)
    n = sub.add_parser("novelty"); n.add_argument("id"); n.add_argument("--searched", required=True)
    n.add_argument("--verdict", required=True); n.add_argument("--known-in")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else find_root(Path.cwd())
    {"step": cmd_step, "novelty": cmd_novelty, "status": cmd_status}[a.cmd](a, root)


if __name__ == "__main__":
    main()
