#!/usr/bin/env python3
"""Seeded-error trials: does the review actually catch errors?

A review that finds nothing proves nothing unless the reviewer would have found an error that was there. Now
and then (before a main theorem is promoted, at a milestone review that runs anyway) a copy of a proof with
one known error is put in the reviewer's batch as an ordinary re-check item. The reviewer is not told which
item, or whether any, holds an error. Its report is then scored against a sealed key.

    plant.py make --claim C007 --builtin [--control]    # a short known proof with one error (or none), from the skill
    plant.py make --claim C007 --source evidence/C002/proof.md --auto sign|number|quantifier|drop-step
                  [--seed N] [--reviewer blue-team] [--by planter-<session>]
    plant.py make --claim C007 --source evidence/C002/proof.md --from scratch/C002-seeded.md \
                  --what "Step 3 uses |x| <= 1 where only |x| <= 2 holds"        (a subtle error written by hand)
    plant.py make --claim C007 --source evidence/C002/proof.md --control         (an unchanged copy: false alarms)
    plant.py score S001 --report blueteam/BT012.md --found --quote "the words of the report that name the error"
    plant.py score S001 --report blueteam/BT012.md --missed
    plant.py status          # per reviewer: trials, caught, missed, false alarms, miss rate, trusted or not
    plant.py due C007        # does promoting C007 need a trial first? (exit 0 no, 2 yes)

--claim is the claim whose review the trial rides in. --source is the proof of a claim that is already verified:
a copy of the proof under review would show its error by comparison. With no verified proof yet, use --builtin.
The copy goes to review/S###/ under the source's file name. The key (what was changed, where) is written
outside the project, under [seeds] key_dir (default ~/.research-os/seeds/<project>/), and its SHA-256 is
recorded in log/seeded.jsonl at once, so the key cannot be changed after the review. Reviewers MUST NOT
read key_dir or log/seeded.jsonl; nobody can enforce that by code, so the rule is in every reviewer's file.

A trial adds no review session: it rides along with a milestone review that runs anyway. `ledger.py
promote` asks for one only for the claim types in [seeds] required_for (default: theorem). When the latest
trial of the blue team was missed, its reviews are not trusted: promotion of those types is refused until a
new trial is caught, and state.py lists the miss under Blockers.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

DEFAULTS = {"required_for": ["theorem"], "reuse": 3, "max_miss_rate": 0.2, "key_dir": "~/.research-os/seeds"}
SIGN = [("<=", "<"), (">=", ">"), ("≤", "<"), ("≥", ">"), ("<", "≤"), (">", "≥")]
QUANT = [("for all", "for some"), ("for every", "for some"), ("for each", "for some"), ("∀", "∃"),
         ("there exists", "for all"), ("there is", "for all"), ("∃", "∀"), ("all", "some")]
STEP = re.compile(r"\b(since|because|by lemma|by theorem|by \(|hence|therefore|thus|it follows)\b", re.I)


def die(msg, code=1):
    print(f"plant: {msg}", file=sys.stderr)
    sys.exit(code)


def lpath(root):
    return root / "log" / "seeded.jsonl"


def policy(root):
    try:
        import tomllib
        got = tomllib.loads((root / "policy.toml").read_text(encoding="utf-8")).get("seeds", {})
    except Exception:  # noqa: BLE001
        got = {}
    return {**DEFAULTS, **got}


def key_dir(root):
    base = Path(os.path.expanduser(policy(root)["key_dir"]))
    return base / re.sub(r"[^A-Za-z0-9]", "-", str(root.resolve())).strip("-")


def load(root):
    trials = {}
    for e in st.read(lpath(root)):
        if e["kind"] == "seed_plant":
            trials[e["id"]] = {**e, "score": None}
        elif e["kind"] == "seed_score" and e["id"] in trials:
            trials[e["id"]]["score"] = e
    return trials


def _eligible(lines):
    return [i for i, ln in enumerate(lines) if ln.strip() and not ln.lstrip().startswith(("#", "```", "%", "--"))]


def mutate(text, kind, rng):
    """Return (new_text, line_no, before, after) with one mechanical error, or None if none fits."""
    lines = text.splitlines()
    cands = []
    for i in _eligible(lines):
        ln = lines[i]
        if kind == "sign":
            for a, b in SIGN:
                if a in ln and not (a in "<>" and re.search(r"<[/a-zA-Z]|->|=>|<-", ln)):
                    cands.append((i, ln.replace(a, b, 1)))
                    break
        elif kind == "number":
            m = list(re.finditer(r"(?<![\w.^_])(\d{1,4})(?![\w.])", ln))
            if m:
                x = rng.choice(m)
                n = int(x.group(1))
                cands.append((i, ln[:x.start()] + str(n + 1 if n != 1 else 2) + ln[x.end():]))
        elif kind == "quantifier":
            for a, b in QUANT:
                if re.search(rf"(?<!\w){re.escape(a)}(?!\w)", ln, re.I):
                    cands.append((i, re.sub(rf"(?<!\w){re.escape(a)}(?!\w)", b, ln, count=1, flags=re.I)))
                    break
        elif kind == "drop-step":
            if STEP.search(ln):
                cands.append((i, None))
    if not cands:
        return None
    i, new = rng.choice(cands)
    before = lines[i]
    out = lines[:i] + ([] if new is None else [new]) + lines[i + 1:]
    return "\n".join(out) + ("\n" if text.endswith("\n") else ""), i + 1, before, new or "(line removed)"


def builtin_trials():
    """The skill's short proofs with a known error. They stay in the skill folder: a project holds no answers."""
    here = Path(__file__).resolve().parent
    dirs = [here / "seeds"]
    sp = here / "SKILL_PATH"
    if sp.exists():
        dirs.append(Path(sp.read_text(encoding="utf-8").strip()) / "scripts" / "seeds")
    for d in dirs:
        if (d / "trials.json").is_file():
            return json.loads((d / "trials.json").read_text(encoding="utf-8"))
    die("the built-in proofs are not found: the research-os skill recorded in tools/research-os/SKILL_PATH is gone "
        "(`rinit.py upgrade` records it again), or use --source with a verified claim's proof")


def cmd_make(a, root):
    try:
        import ledger
        C = ledger.claims(root)
    except (Exception, SystemExit):  # noqa: BLE001
        C = {}
    if a.claim not in C:
        die(f"no claim {a.claim} in the ledger")
    trials = load(root)
    sid = f"S{len(trials) + 1:03d}"
    if a.builtin:
        used = {t.get("copy", "").split("/")[-1] for t in trials.values()}
        pool = [t for t in builtin_trials() if t["name"] + ".md" not in used] or builtin_trials()
        t = random.Random(a.seed).choice(pool)
        src, text = Path(t["name"] + ".md"), t["good"]
        a.source = f"builtin:{t['name']}"
    elif a.source:
        src = (root / a.source)
        if not src.is_file():
            die(f"source not found: {a.source}")
        rel = str(src.resolve().relative_to(root))
        own = [c["id"] for c in C.values() if c["status"] != "verified" and rel in ledger.proof_files(root, c)]
        if own and a.reviewer == "blue-team":
            die(f"{rel} is the proof of {', '.join(own)}, which is still to be reviewed: the reviewer would find the error "
                "by comparing the two texts. Use --builtin, or the proof of a verified claim")
        text = src.read_text(encoding="utf-8", errors="replace")
    else:
        die("give --builtin, or --source with the proof of a verified claim")
    key = {"id": sid, "claim": a.claim, "source": a.source, "reviewer": a.reviewer, "control": bool(a.control)}
    if a.control:
        new = text
        key.update(kind="control", what="no error: an unchanged copy, to count false alarms")
    elif a.builtin:
        new = t["bad"]
        key.update(kind="builtin", what=t["what"])
    elif a.auto:
        seed = a.seed if a.seed is not None else int.from_bytes(os.urandom(4), "big")
        got = mutate(text, a.auto, random.Random(seed))
        if not got:
            die(f"no line in {a.source} fits --auto {a.auto}; try another kind or write the error by hand (--from)")
        new, line, before, after = got
        key.update(kind=a.auto, seed=seed, line=line, before=before, after=after,
                   what=f"line {line}: {before.strip()[:120]!r} -> {after.strip()[:120]!r}")
    elif a.from_file:
        f = root / a.from_file
        if not f.is_file():
            die(f"--from file not found: {a.from_file}")
        if not a.what or len(a.what.split()) < 6:
            die("--what describes the planted error and where it is, in at least six words")
        new = f.read_text(encoding="utf-8", errors="replace")
        if new == text:
            die("the --from copy is identical to the source: use --control for a clean copy")
        diff = [i + 1 for i, (x, y) in enumerate(zip(text.splitlines(), new.splitlines())) if x != y]
        key.update(kind="manual", what=a.what, lines=diff[:20])
    else:
        die("give --builtin, --auto KIND, --from FILE --what ..., or --control")
    out = root / "review" / sid / src.name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(new, encoding="utf-8")
    kd = key_dir(root)
    kd.mkdir(parents=True, exist_ok=True)
    blob = json.dumps(key, ensure_ascii=False, sort_keys=True)
    (kd / f"{sid}.json").write_text(blob, encoding="utf-8")
    st.append(lpath(root), {"kind": "seed_plant", "id": sid, "claim": a.claim, "reviewer": a.reviewer,
                            "copy": str(out.relative_to(root)), "commit": hashlib.sha256(blob.encode()).hexdigest(),
                            "control": bool(a.control), "by": a.by})
    print(f"{sid}: review copy {out.relative_to(root)}; key sealed outside the project")
    print(f"next: put {out.relative_to(root)} in the milestone review batch of {a.claim} ({a.reviewer}) as one more item, "
          f"reviewed in full like every item. Do not say whether it holds an error. Then score it: "
          f"`plant.py score {sid} --report <the report> --found --quote \"...\"` or `--missed`.")


def cmd_score(a, root):
    trials = load(root)
    t = trials.get(a.id) or die(f"no trial {a.id}")
    if t["score"]:
        die(f"{a.id} is already scored ({t['score']['result']})")
    kf = key_dir(root) / f"{a.id}.json"
    if not kf.is_file():
        die(f"the key of {a.id} is not in {kf.parent}: it was planted on another computer or the key was removed")
    blob = kf.read_text(encoding="utf-8")
    if hashlib.sha256(blob.encode()).hexdigest() != t["commit"]:
        die(f"the key of {a.id} changed after it was planted: the trial cannot be scored")
    key = json.loads(blob)
    rep = root / a.report
    if not rep.is_file():
        die(f"report not found: {a.report}")
    if a.found == a.missed:
        die("say --found (with --quote) or --missed")
    if a.found:
        if not a.quote or " ".join(a.quote.split()) not in " ".join(rep.read_text(encoding="utf-8", errors="replace").split()):
            die("--found needs --quote: words copied from the report that name the error (they must be in the report)")
    result = ("false-alarm" if a.found else "clean") if key["control"] else ("caught" if a.found else "missed")
    st.append(lpath(root), {"kind": "seed_score", "id": a.id, "result": result, "report": a.report,
                            "reviewer": t["reviewer"], "quote": a.quote or "", "key": key})
    print(f"{a.id}: {result}. The key was: {key['what']}")
    if result == "missed":
        print(f"the {t['reviewer']} missed a known error: its reviews are not trustworthy until a new trial is "
              "caught. Re-run the review of the claims it passed in that batch with a sharper brief.")
    return 0


def summary(root):
    rows = {}
    for t in load(root).values():
        if not t["score"]:
            continue
        r = rows.setdefault(t["reviewer"], {"trials": 0, "caught": 0, "missed": 0, "clean": 0, "false-alarm": 0,
                                            "last": None})
        res = t["score"]["result"]
        r[res] += 1
        r["trials"] += 1
        if res in ("caught", "missed"):
            r["last"] = (t["id"], res, t["score"]["seq"])
    return rows


def trusted(root, reviewer="blue-team"):
    """(trusted, why)."""
    r = summary(root).get(reviewer)
    if not r or not r["last"]:
        return None, f"no scored trial of the {reviewer} yet"
    if r["last"][1] == "missed":
        return False, f"the {reviewer} missed the planted error in {r['last'][0]}"
    seeded = r["caught"] + r["missed"]
    rate = r["missed"] / seeded if seeded else 0.0
    if seeded >= 3 and rate > policy(root)["max_miss_rate"]:
        return False, f"the {reviewer} missed {r['missed']} of {seeded} planted errors ({rate:.0%})"
    return True, f"the {reviewer} caught the planted error in {r['last'][0]}"


def gate_reasons(root, c):
    """(hard, notes) for ledger.py promote."""
    pol = policy(root)
    if c["type"] not in pol["required_for"]:
        return [], []
    ok, why = trusted(root)
    if ok is None:
        return [f"no seeded-error trial of the blue team yet: plant one in the milestone review "
                f"(`plant.py make --claim {c['id']} --builtin`) and score it before promoting a {c['type']}"], []
    if not ok:
        return [f"review not trusted: {why}. Run a new trial and have it caught before promoting a {c['type']}"], []
    r = summary(root)["blue-team"]
    since = 0
    try:
        import ledger
        C = ledger.claims(root)
        since = sum(1 for e in st.read(ledger.lpath(root)) if e["kind"] == "promote"
                    and C.get(e["id"], {}).get("type") in pol["required_for"] and e["ts"] > _ts_of(root, r["last"][0]))
    except (Exception, SystemExit):  # noqa: BLE001
        pass
    if since >= pol["reuse"]:
        return [f"the last caught trial ({r['last'][0]}) has covered {since} promotions already ([seeds] reuse = "
                f"{pol['reuse']}): plant a new one in the next milestone review"], []
    open_ = [t["id"] for t in load(root).values() if not t["score"]]
    return [], ([f"seeded trial(s) not yet scored: {', '.join(open_)}"] if open_ else [])


def _ts_of(root, sid):
    for e in st.read(lpath(root)):
        if e["kind"] == "seed_score" and e["id"] == sid:
            return e["ts"]
    return ""


def cmd_status(a, root):
    rows = summary(root)
    open_ = [t["id"] for t in load(root).values() if not t["score"]]
    if not rows and not open_:
        print("no seeded-error trials yet")
        return 0
    for rv, r in rows.items():
        seeded = r["caught"] + r["missed"]
        rate = f"{r['missed'] / seeded:.0%}" if seeded else "-"
        ok, why = trusted(root, rv)
        print(f"{rv}: {r['trials']} trial(s): caught {r['caught']}, missed {r['missed']} (miss rate {rate}); "
              f"controls clean {r['clean']}, false alarms {r['false-alarm']}. "
              + ("TRUSTED" if ok else "NOT TRUSTED" if ok is False else "untested") + f": {why}")
    if open_:
        print(f"not yet scored: {', '.join(open_)}")
    return 0


def cmd_due(a, root):
    try:
        import ledger
        c = ledger.claims(root).get(a.claim)
    except (Exception, SystemExit):  # noqa: BLE001
        c = None
    if not c:
        die(f"no claim {a.claim}")
    hard, notes = gate_reasons(root, c)
    for x in hard + notes:
        print(x)
    if not hard:
        print(f"{a.claim}: no trial needed before promotion")
    return 2 if hard else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make"); m.add_argument("--claim", required=True); m.add_argument("--source")
    m.add_argument("--builtin", action="store_true", help="a short proof with a known error that ships with the skill")
    m.add_argument("--auto", choices=["sign", "number", "quantifier", "drop-step"])
    m.add_argument("--from", dest="from_file"); m.add_argument("--what"); m.add_argument("--control", action="store_true")
    m.add_argument("--seed", type=int); m.add_argument("--reviewer", default="blue-team")
    m.add_argument("--by", default="planter")
    s = sub.add_parser("score"); s.add_argument("id"); s.add_argument("--report", required=True)
    s.add_argument("--found", action="store_true"); s.add_argument("--missed", action="store_true")
    s.add_argument("--quote")
    sub.add_parser("status")
    d = sub.add_parser("due"); d.add_argument("claim")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else st.find_root()
    return {"make": cmd_make, "score": cmd_score, "status": cmd_status, "due": cmd_due}[a.cmd](a, root) or 0


if __name__ == "__main__":
    sys.exit(main())
