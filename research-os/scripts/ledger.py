#!/usr/bin/env python3
"""Claim ledger and the write gate for results/.

    ledger.py add C007 --type lemma --statement "..." --author agent-A [--depends C003,C004]
    ledger.py restate C007 --statement "..." --why "..."     # old evidence no longer counts
    ledger.py evidence C007 --kind independent-review --by agent-B --level V2 \
              --artifact evidence/C007/review.md [--note "..."] [--open-critical 0 --open-major 0]
    ledger.py promote C007        # runs the gate; on success writes results/C007.md
    ledger.py demote C007 --reason "..."      # retract; dependents are suspended
    ledger.py refute C007 --by-claim C012     # a verified counterexample kills it
    ledger.py reopen C007 --why "..."         # after a retraction; all earlier evidence is void
    ledger.py belief C007 --p 0.7 --why "..." [--by agent-A]   # credence that it is true; never counted by the gate
    ledger.py calibration                     # how good were the credences of claims that have been settled?
    ledger.py show C007 | status | check

Source of truth: ledger/claims.jsonl (hash-chained, append-only). results/ is
written only by `promote` and `demote`; `check` reports any file there that the
ledger did not write. Rules live in policy.toml at the project root.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

LEVELS = ["V0", "V1", "V2", "V3", "V4", "V5"]
KIND_LEVEL = {"self-check": "V1", "exact-check": "V2", "independent-method": "V2",
              "independent-implementation": "V2", "independent-review": "V2", "coverage-map": "V2",
              "counterexample-search": "V3", "blue-team": "V3", "certificate": "V4", "formal": "V4",
              "source-read": "L", "external": "V5"}


def die(msg):
    sys.exit(f"ledger: {msg}")


def lpath(root):
    return root / "ledger" / "claims.jsonl"


def shash(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


def formal_report_ok(path: Path, cid: str) -> bool:
    """Does PATH look like a passing `lean_audit.py verify` report covering claim CID?"""
    if not path.is_file():
        return False
    lines = path.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    claims_line = next((ln for ln in lines if ln.startswith("claims:")), "")
    return (bool(lines) and lines[0].startswith("# lean_audit verify report")
            and lines[-1].strip() == "lean_audit verify: PASS"
            and cid in [c.strip() for c in claims_line[len("claims:"):].split(",")])


def policy(root):
    p = root / "policy.toml"
    if not p.exists():
        die("policy.toml missing at project root")
    return tomllib.loads(p.read_text(encoding="utf-8"))


def claims(root):
    C = {}
    for e in st.read(lpath(root)):
        k, cid = e["kind"], e.get("id")
        if k == "claim_add":
            C[cid] = {"id": cid, "type": e["type"], "statement": e["statement"], "shash": e["shash"],
                      "author": e["author"], "depends": e["depends"], "status": "open",
                      "evidence": [], "history": [e], "beliefs": []}
        elif cid in C:
            c = C[cid]
            c["history"].append(e)
            if k == "restate":
                c.update(statement=e["statement"], shash=e["shash"])
                if c["status"] == "verified":
                    c["status"] = "suspended"
            elif k == "evidence":
                c["evidence"].append(e)
            elif k == "belief":
                c["beliefs"].append(e)
            elif k == "promote":
                c["status"] = "verified"; c["promoted"] = e
            elif k == "reopen":
                c["status"] = "open"; c["reopened_at"] = e["seq"]
            elif k in ("demote", "refute"):
                c["status"] = "retracted" if k == "demote" else "refuted"
            elif k == "suspend":
                c["status"] = "suspended"
    return C


def live_evidence(root, c):
    """Evidence that still counts: same statement hash, artifacts unchanged."""
    good, stale = [], []
    for e in c["evidence"]:
        why = None
        if e["shash"] != c["shash"]:
            why = "statement changed after this evidence"
        elif e["seq"] < c.get("reopened_at", 0):
            why = "recorded before the claim was withdrawn and reopened"
        for art in e["artifacts"]:
            p = root / art["path"]
            if not p.exists():
                why = f"artifact {art['path']} is gone"
            elif art["sha256"] and st.sha256_file(p) != art["sha256"]:
                why = f"artifact {art['path']} changed after this evidence"
        (stale if why else good).append((e, why))
    return [e for e, _ in good], stale


def counted(pol, c, ev):
    """From live evidence, keep what the gate counts; say why the rest is ignored."""
    reasons = []
    indep = set(pol.get("independence", {}).get("kinds", []))
    usable = []
    for e in ev:
        if e["ev_kind"] in indep and e["by"] == c["author"]:
            reasons.append(f"ignored evidence #{e['seq']} ({e['ev_kind']}): by the author '{c['author']}', not independent")
            continue
        usable.append(e)
    bts = [e for e in usable if e["ev_kind"] == "blue-team"]
    for e in bts[:-1]:
        reasons.append(f"ignored evidence #{e['seq']} (blue-team): superseded by the later report #{bts[-1]['seq']}")
    if bts:
        last = bts[-1]
        usable = [e for e in usable if e["ev_kind"] != "blue-team"]
        if last.get("open_critical", 1) or last.get("open_major", 1):
            reasons.append(f"latest blue-team report #{last['seq']} still has open issues "
                           f"(critical {last.get('open_critical')}, major {last.get('open_major')})")
        else:
            usable.append(last)
    return usable, reasons


def gate(root, C, cid):
    """Return (ok, reasons, level). Never writes."""
    pol = policy(root)
    c = C[cid]
    rule = pol.get("types", {}).get(c["type"])
    if rule is None:
        return False, [f"type '{c['type']}' has no rule in policy.toml"], "V0"
    reasons = []
    if c["status"] in ("retracted", "refuted"):
        reasons.append(f"claim is {c['status']}")
    ev, stale = live_evidence(root, c)
    for e, why in stale:
        reasons.append(f"ignored evidence #{e['seq']} ({e['ev_kind']}): {why}")
    usable, notes = counted(pol, c, ev)
    reasons += notes
    have = {e["ev_kind"] for e in usable}
    for req in rule.get("require", []):
        opts = req.split("|")
        if not have.intersection(opts):
            reasons.append(f"missing evidence: {' or '.join(opts)}")
    if rule.get("min_level") == "L":
        level = "L" if "source-read" in have else "V0"
    else:
        lv = [KIND_LEVEL[k] for k in have if KIND_LEVEL.get(k, "V0") in LEVELS]
        level = max(lv, key=LEVELS.index) if lv else "V0"
        if LEVELS.index(level) < LEVELS.index(rule["min_level"]):
            reasons.append(f"level {level} < required {rule['min_level']}")
    for d in c["depends"]:
        if d not in C:
            reasons.append(f"depends on unknown claim {d}")
        elif C[d]["status"] != "verified":
            reasons.append(f"depends on {d}, which is {C[d]['status']}, not verified")
    hard = [r for r in reasons if not r.startswith("ignored evidence")]
    return (not hard), reasons, level


def write_result(root, c, level, note, banner=None):
    res = root / "results"
    res.mkdir(exist_ok=True)
    pol = policy(root)
    prefer = pol["types"].get(c["type"], {}).get("prefer")
    ev, _ = counted(pol, c, live_evidence(root, c)[0])
    kinds = {e["ev_kind"] for e in ev}
    stamp = []
    if c["type"] == "numerical":
        stamp.append("SUPPORTED (numerical evidence, not a proof)")
    if prefer and prefer not in kinds:
        stamp.append(f"NOT {prefer.upper()}ISED" if prefer == "formal" else f"no {prefer} evidence")
    L = [f"# {c['id']} ({c['type']})", ""]
    if banner:
        L += [f"> **{banner}**", ""]
    L += [f"**Status:** {c['status']} · level {level}" + (f" · {' · '.join(stamp)}" if stamp else ""), "",
          "## Statement", "", c["statement"], "", f"Statement hash: `{c['shash'][:16]}`", ""]
    if c["depends"]:
        L += ["## Depends on", ""] + [f"- [{d}]({d}.md)" for d in c["depends"]] + [""]
    L += ["## Evidence that counted", ""]
    for e in ev:
        arts = ", ".join(f"`{a['path']}`" for a in e["artifacts"]) or "no artifact"
        L.append(f"- {e['ev_kind']} ({KIND_LEVEL.get(e['ev_kind'])}) by {e['by']}, {e['ts']}: {e['note']} [{arts}]")
    if note:
        L += ["", f"Note: {note}"]
    L += ["", "Written by `ledger.py`. Do not edit by hand.", ""]
    text = "\n".join(L)
    (res / f"{c['id']}.md").write_text(text, encoding="utf-8")
    h = hashlib.sha256(text.encode()).hexdigest()
    st.append(lpath(root), {"kind": "result_written", "id": c["id"], "sha256": h})
    return h


def write_index(root, C):
    L = ["# Results index", "", "Generated by `ledger.py`. Only claims that passed the gate appear as verified.", "",
         "| Claim | Type | Status | Statement |", "|---|---|---|---|"]
    for c in C.values():
        if (root / "results" / f"{c['id']}.md").exists():
            s = c["statement"].replace("|", "\\|").replace("\n", " ")
            L.append(f"| [{c['id']}]({c['id']}.md) | {c['type']} | {c['status']} | {s[:110]} |")
    (root / "results").mkdir(exist_ok=True)
    text = "\n".join(L) + "\n"
    (root / "results" / "INDEX.md").write_text(text, encoding="utf-8")
    st.append(lpath(root), {"kind": "result_written", "id": "INDEX",
                            "sha256": hashlib.sha256(text.encode()).hexdigest()})


def cascade(root, C, cid, reason):
    for d in [x for x in C.values() if cid in x["depends"] and x["status"] == "verified"]:
        st.append(lpath(root), {"kind": "suspend", "id": d["id"], "reason": f"{cid}: {reason}"})
        d["status"] = "suspended"
        write_result(root, d, "-", "", banner=f"SUSPENDED: depends on {cid}, which was withdrawn ({reason}). "
                     "Re-verify before use.")
        print(f"suspended {d['id']}")
        cascade(root, C, d["id"], reason)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("id"); a.add_argument("--type", required=True)
    a.add_argument("--statement", required=True); a.add_argument("--author", required=True)
    a.add_argument("--depends", default="")
    r = sub.add_parser("restate"); r.add_argument("id"); r.add_argument("--statement", required=True)
    r.add_argument("--why", required=True)
    e = sub.add_parser("evidence"); e.add_argument("id"); e.add_argument("--kind", required=True)
    e.add_argument("--by", required=True); e.add_argument("--note", default="")
    e.add_argument("--artifact", action="append"); e.add_argument("--open-critical", type=int)
    e.add_argument("--open-major", type=int)
    p = sub.add_parser("promote"); p.add_argument("id"); p.add_argument("--note", default="")
    d = sub.add_parser("demote"); d.add_argument("id"); d.add_argument("--reason", required=True)
    f = sub.add_parser("refute"); f.add_argument("id"); f.add_argument("--by-claim", required=True)
    ro = sub.add_parser("reopen"); ro.add_argument("id"); ro.add_argument("--why", required=True)
    b = sub.add_parser("belief"); b.add_argument("id"); b.add_argument("--p", type=float, required=True)
    b.add_argument("--why", required=True); b.add_argument("--by", default="")
    s = sub.add_parser("show"); s.add_argument("id")
    sub.add_parser("status"); sub.add_parser("check"); sub.add_parser("calibration")
    o = ap.parse_args(argv)
    root = Path(o.root).resolve() if o.root else st.find_root()
    C = claims(root)
    pol = policy(root)

    if o.cmd == "add":
        if o.id in C:
            die(f"{o.id} exists; use restate to change its statement")
        if o.type not in pol.get("types", {}):
            die(f"unknown type {o.type}; policy.toml has {', '.join(pol['types'])}")
        deps = [x for x in o.depends.split(",") if x]
        st.append(lpath(root), {"kind": "claim_add", "id": o.id, "type": o.type, "statement": o.statement,
                                "shash": shash(o.statement), "author": o.author, "depends": deps})
        print(f"{o.id} added ({o.type}, open)")
    elif o.cmd == "restate":
        c = C.get(o.id) or die(f"no claim {o.id}")
        st.append(lpath(root), {"kind": "restate", "id": o.id, "statement": o.statement,
                                "shash": shash(o.statement), "why": o.why})
        if c["status"] == "verified":
            c.update(statement=o.statement, shash=shash(o.statement), status="suspended")
            write_result(root, c, "-", "", banner="SUSPENDED: statement changed; earlier evidence no longer counts.")
            cascade(root, C, o.id, "statement changed")
        print(f"{o.id} restated; earlier evidence no longer counts")
    elif o.cmd == "evidence":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if o.kind not in KIND_LEVEL:
            die(f"unknown kind {o.kind}; known: {', '.join(KIND_LEVEL)}")
        if o.kind == "blue-team" and (o.open_critical is None or o.open_major is None):
            die("blue-team evidence needs --open-critical N --open-major N from the report")
        indep = set(pol.get("independence", {}).get("kinds", []))
        if o.kind in indep and o.by == c["author"]:
            die(f"{o.kind} evidence must come from someone other than the author '{c['author']}' "
                "(a fresh-context agent, another person or another tool)")
        if not o.artifact and o.kind not in ("self-check",):
            die(f"{o.kind} evidence needs --artifact (the script, certificate, review or report)")
        arts = []
        for pth in o.artifact or []:
            fp = (root / pth).resolve()
            if not fp.exists():
                die(f"artifact not found: {pth}")
            arts.append({"path": str(fp.relative_to(root)), "sha256": st.sha256_file(fp) if fp.is_file() else None})
        if o.kind == "formal" and not any(formal_report_ok(root / pth, o.id) for pth in o.artifact or []):
            die("formal evidence needs, among its --artifact files, the report written by "
                "`lean_audit.py verify --report FILE` that lists this claim and ends with "
                "'lean_audit verify: PASS'. A Lean file that was not compiled and audited is not evidence")
        rec = {"kind": "evidence", "id": o.id, "ev_kind": o.kind, "by": o.by, "note": o.note,
               "shash": c["shash"], "artifacts": arts}
        if o.kind == "blue-team":
            rec.update(open_critical=o.open_critical, open_major=o.open_major)
        st.append(lpath(root), rec)
        print(f"evidence recorded for {o.id}: {o.kind} ({KIND_LEVEL[o.kind]}) by {o.by}")
    elif o.cmd == "promote":
        if o.id not in C:
            die(f"no claim {o.id}")
        ok, reasons, level = gate(root, C, o.id)
        if not ok:
            st.append(lpath(root), {"kind": "refused", "id": o.id, "reasons": reasons})
            print(f"REFUSED: {o.id} stays out of results/ (refusal recorded):")
            for r in reasons:
                print("  -", r)
            return 2
        c = C[o.id]
        c["status"] = "verified"
        h = write_result(root, c, level, o.note)
        st.append(lpath(root), {"kind": "promote", "id": o.id, "level": level, "result_sha256": h,
                                "shash": c["shash"]})
        C = claims(root)
        write_index(root, C)
        for r in reasons:
            print("  note:", r)
        print(f"PROMOTED {o.id} at level {level} -> results/{o.id}.md")
    elif o.cmd in ("demote", "refute"):
        c = C.get(o.id) or die(f"no claim {o.id}")
        if o.cmd == "refute":
            k = C.get(o.by_claim) or die(f"no claim {o.by_claim}")
            if k["status"] != "verified" or k["type"] != "counterexample":
                die(f"{o.by_claim} must be a verified counterexample")
            reason = f"refuted by {o.by_claim}"
            st.append(lpath(root), {"kind": "refute", "id": o.id, "by_claim": o.by_claim})
        else:
            reason = o.reason
            st.append(lpath(root), {"kind": "demote", "id": o.id, "reason": reason})
        c["status"] = "retracted" if o.cmd == "demote" else "refuted"
        if (root / "results" / f"{o.id}.md").exists():
            write_result(root, c, "-", "", banner=f"WITHDRAWN: {reason}. Kept for the record; do not cite.")
        cascade(root, C, o.id, reason)
        write_index(root, claims(root))
        print(f"{o.id} {c['status']}: {reason}")
    elif o.cmd == "reopen":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if c["status"] not in ("retracted", "suspended"):
            die(f"{o.id} is {c['status']}; only a retracted or suspended claim is reopened "
                "(a refuted claim stays refuted: add a new, corrected claim instead)")
        st.append(lpath(root), {"kind": "reopen", "id": o.id, "why": o.why})
        print(f"{o.id} open again; all earlier evidence is void, verify it afresh")
    elif o.cmd == "belief":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if not 0.0 <= o.p <= 1.0:
            die("--p is a probability between 0 and 1")
        if c["status"] in ("verified", "refuted"):
            die(f"{o.id} is already {c['status']}: credence is for claims still open")
        prev = c["beliefs"][-1]["p"] if c["beliefs"] else None
        st.append(lpath(root), {"kind": "belief", "id": o.id, "p": o.p, "why": o.why, "by": o.by})
        print(f"{o.id} credence {o.p:.2f}" + (f" (was {prev:.2f})" if prev is not None else "") +
              ". Credence guides what to try next; it never counts as evidence.")
    elif o.cmd == "calibration":
        rows = []
        for c in C.values():
            if c["status"] in ("verified", "refuted") and c["beliefs"]:
                rows.append((c["id"], c["beliefs"][-1]["p"], 1.0 if c["status"] == "verified" else 0.0))
        if not rows:
            print("no settled claim had a recorded credence yet")
            return 0
        brier = sum((p - y) ** 2 for _, p, y in rows) / len(rows)
        for cid, p_, y in rows:
            print(f"{cid:6} said {p_:.2f}  ->  {'true' if y else 'false'}")
        print(f"{len(rows)} settled claims, Brier score {brier:.3f} (0 is perfect; always saying 0.5 scores 0.250)")
    elif o.cmd == "show":
        c = C.get(o.id) or die(f"no claim {o.id}")
        ok, reasons, level = gate(root, C, o.id)
        print(f"{c['id']} [{c['type']}] {c['status']} · current level {level} · gate {'PASS' if ok else 'FAIL'}")
        print(f"  {c['statement']}")
        for e in c["evidence"]:
            print(f"  ev #{e['seq']} {e['ev_kind']} by {e['by']}: {e['note']}")
        for e in c["beliefs"]:
            print(f"  credence {e['p']:.2f} ({e['ts'][:10]}): {e['why']}")
        for r in reasons:
            print("  -", r)
    elif o.cmd == "status":
        for c in C.values():
            ok, _, level = gate(root, C, c["id"])
            cr = f"p={c['beliefs'][-1]['p']:.2f}" if c["beliefs"] and c["status"] not in ("verified", "refuted") else ""
            print(f"{c['id']:6} {c['type']:14} {c['status']:10} {level:3} gate={'PASS' if ok else 'fail'} {cr:6} "
                  f"{c['statement'][:70]}")
    elif o.cmd == "check":
        probs = st.verify_chain(lpath(root))
        written = {}
        for e in st.read(lpath(root)):
            if e["kind"] == "result_written":
                written[e["id"]] = e["sha256"]
        res = root / "results"
        for f in sorted(res.glob("*.md")) if res.exists() else []:
            cid = f.stem
            if cid == "README":
                continue
            if cid not in written:
                probs.append(f"results/{f.name} was not written by ledger.py: written by hand?")
            elif hashlib.sha256(f.read_bytes()).hexdigest() != written[cid]:
                probs.append(f"results/{f.name} differs from what ledger.py wrote: edited by hand?")
        for cid in written:
            if not (res / f"{cid}.md").exists():
                probs.append(f"results/{cid}.md was written by ledger.py and has since been deleted")
        for c in C.values():
            if c["status"] == "verified":
                ok, reasons, _ = gate(root, C, c["id"])
                if not ok:
                    probs.append(f"{c['id']} is verified but no longer passes the gate: " + "; ".join(reasons))
        for p_ in probs:
            print("ERROR", p_)
        print(f"{len(C)} claims, {len(probs)} problems")
        return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
