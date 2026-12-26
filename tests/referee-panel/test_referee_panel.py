#!/usr/bin/env python3
"""Self-test for the referee-panel skill: the anti-nitpick rules refuse what they should and accept what they
should, the cross-examination settles each case of its table, the gate gives 0 on a confirmed fatal point and
keeps the design panel closed, scoring, merged findings, re-review, staleness, the Lean scan, seeded errors and
calibration, the external seat's consent rule, and the four trial runs score right against their keys.
Run: python tests/referee-panel/test_referee_panel.py (no pytest needed)."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SK = REPO / "referee-panel"
P = SK / "scripts"
EX = REPO / "extras" / "referee-panel" / "examples"
sys.path.insert(0, str(REPO / "tests" / "install"))
import linkcheck  # noqa: E402

fails = 0


def run(*args, cwd=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


HEAD = "seat: {s}\nconfidence: 4\n{rating}summary: s\nchecked: everything\nnot_checked: nothing\n\n"
FATAL = ("### F{n}\nseverity: fatal\ntype: logic\nclaim: T1\nlocation: proof of Theorem 4, degree-5 case\n"
         "issue: the two swaps interfere\nbreaks: if true, Theorem 4 is unproved: the second swap does not follow\n"
         "evidence: an 11-vertex triangulation where both swaps leave edge b-e coloured 2\nrepair: none known\n\n")


def report(d, seat, body="", rating=""):
    (d / "reports" / f"{seat}.md").write_text(HEAD.format(s=seat, rating=rating) + body, encoding="utf-8")


def answer(d, fid, role, verdict, extra=""):
    (d / "xexam" / f"{fid}.{role}.md").write_text(f"verdict: {verdict}\nevidence: checked it\n{extra}", encoding="utf-8")


def new_review(tmp, name="kempe-four-colour", venue="Annals"):
    sub = Path(tmp) / name
    shutil.copytree(EX / name / "submission", sub)
    rc, out = run(P / "rp.py", "init", sub, "--venue", venue)
    d = sub / "referee"
    for f in ("claims.json", "notation.md"):
        shutil.copy(EX / name / "chair" / f, d / f)
    return rc, out, sub, d


with tempfile.TemporaryDirectory() as tmp:
    # --- install shape
    n, bad = linkcheck.check(SK)
    expect(f"all {n} file references inside referee-panel resolve", not bad, "\n".join(bad[:10]))
    expect("exactly one SKILL.md, with name and description",
           [str(p.relative_to(SK)) for p in SK.rglob("SKILL.md")] == ["SKILL.md"]
           and "name: referee-panel" in (SK / "SKILL.md").read_text())
    expect("no answer key inside the installed skill", not list(SK.rglob("KEY.json")))
    for f in sorted(P.glob("*.py")):
        rc, out = run(f, "--help")
        expect(f"{f.name} --help", rc == 0, out)

    # --- init and claim map
    rc, out, sub, d = new_review(tmp)
    expect("init records files and picks proof and statement seats", rc == 0 and "proof, statement" in out, out)
    rc, out = run(P / "rp.py", "--dir", d, "claims", "check")
    expect("claim map of the Kempe example passes", rc == 0 and "headline T1" in out, out)
    cl = json.loads((d / "claims.json").read_text())
    bad_map = {"claims": cl["claims"] + [{"id": "X", "kind": "lemma", "statement": "s", "location": "l",
                                          "depends_on": ["Y"]}]}
    (d / "claims.json").write_text(json.dumps(bad_map))
    rc, out = run(P / "rp.py", "--dir", d, "claims", "check")
    expect("claim map with an unknown dependency is refused", rc == 1 and "unknown Y" in out, out)
    (d / "claims.json").write_text(json.dumps(cl))

    # --- the anti-nitpick checker
    def check(body, seat="proof", rating=""):
        report(d, seat, body, rating)
        return run(P / "rp.py", "--dir", d, "check", seat)

    rc, out = check(FATAL.format(n=1))
    expect("a well-formed fatal point passes the checker", rc == 0, out)
    rc, out = check(FATAL.format(n=1).replace("evidence: an 11-vertex triangulation where both swaps leave edge b-e coloured 2\n", ""))
    expect("a fatal point without evidence is refused", rc == 1 and "needs `evidence:`" in out, out)
    rc, out = check(FATAL.format(n=1).replace("breaks: if true, Theorem 4 is unproved: the second swap does not follow",
                                              "breaks: this part could be clearer"))
    expect("a fatal point whose `breaks:` names nothing that fails is refused", rc == 1 and "must say what no longer holds" in out, out)
    rc, out = check(FATAL.format(n=1).replace("issue: the two swaps interfere", "issue: awkward wording in this sentence"))
    expect("a fatal point that is about wording is refused", rc == 1 and "wording point" in out, out)
    rc, out = check(FATAL.format(n=1).replace("type: logic", "type: presentation"))
    expect("a presentation point can never be fatal", rc == 1 and "never fatal" in out, out)
    rc, out = check(FATAL.format(n=1).replace("claim: T1", "claim: L2"))
    expect("fatal on a non-headline claim needs `propagates:`", rc == 1 and "propagates" in out, out)
    rc, out = check(FATAL.format(n=1).replace("claim: T1", "claim: L2") + "")
    rc2, out2 = check(FATAL.format(n=1).replace("claim: T1", "claim: L2\npropagates: T1 uses Lemma 2 in every case"))
    expect("... and passes with it", rc2 == 0, out2)
    rc, out = check(FATAL.format(n=1).replace("claim: T1", "claim: Z9"))
    expect("a claim id that is not in the map is refused", rc == 1 and "not in claims.json" in out, out)
    minors = "".join(f"### F{i}\nseverity: minor\ntype: citation\nclaim: general\nlocation: §1\nissue: cite X{i}\n\n"
                     for i in range(1, 9))
    rc, out = check(minors)
    expect("more than six minor points from one seat is refused", rc == 1 and "limit 6" in out, out)
    rc, out = check("### F1\nseverity: presentation\ntype: presentation\nclaim: general\nlocation: Fig 1\nissue: small labels\n")
    expect("only the presentation seat raises presentation points", rc == 1 and "belong to the presentation seat" in out, out)
    rc, out = run(P / "rp.py", "--dir", d, "brief", "presentation")
    expect("the design panel cannot be briefed before the gate", rc == 1 and "only after the soundness gate" in out, out)

    # --- cross-examination: independent discovery, refutation, defender + reply, disputed
    report(d, "proof", FATAL.format(n=1) + FATAL.format(n=2).replace("claim: T1", "claim: T1"))
    report(d, "statement", FATAL.format(n=1))
    run(P / "rp.py", "--dir", d, "merge", "statement-F1", "proof-F1")
    rc, out = run(P / "rp.py", "--dir", d, "xexam", "plan")
    expect("a point found by every competent seat needs no verifier", "proof-F1" in out and "found independently" in out, out)
    expect("the other point gets the statement seat as verifier", "proof-F2" in out and "verifier statement" in out, out)
    rc, out = run(P / "rp.py", "--dir", d, "xexam", "close")
    expect("close waits for missing answers", rc == 1 and "WAIT" in out, out)
    answer(d, "proof-F1", "defender", "none")
    answer(d, "proof-F2", "verifier", "refute")
    answer(d, "proof-F2", "defender", "full")
    rc, out = run(P / "rp.py", "--dir", d, "xexam", "close")
    expect("close settles: independently found + no defence = confirmed; refuted = refuted",
           rc == 0 and "1 confirmed, 1 refuted" in out, out)
    rc, out = run(P / "rp.py", "--dir", d, "verdict")
    v = json.loads((d / "verdict.json").read_text())
    expect("a confirmed fatal point: score 0, sent back", v["gate"] == "fail" and v["score"] == 0
           and v["decision"] == "reject-resubmit", out)
    rc, out = run(P / "rp.py", "--dir", d, "brief", "novelty")
    expect("after a failed gate the design panel stays closed", rc == 1, out)
    rc, out = run(P / "rp.py", "--dir", d, "report")
    rep = (d / "REPORT.md").read_text()
    expect("the report opens with 0 and send-back, names the failing claim, lists the refuted point, skips design",
           "0 分，打回重做" in rep and "不成立的结论：T1" in rep and "proof-F2" in rep.split("被复核推翻")[1]
           and "已跳过" in rep, rep[:600])
    expect("found by both seats is shown", "proof + statement" in rep, rep[:900])

    # settle table, directly
    sys.path.insert(0, str(P))
    import rp  # noqa: E402
    cases = {("confirm", "none", ""): "confirmed", ("confirm", "partial", ""): "confirmed",
             ("confirm", "full", "confirm"): "confirmed", ("confirm", "full", "refute"): "refuted",
             ("confirm", "full", ""): "needs-reply", ("refute", "none", ""): "refuted",
             ("unclear", "none", ""): "confirmed", ("unclear", "full", ""): "disputed",
             ("unclear", "partial", ""): "disputed"}
    got = {k: rp.settle(k[0], k[1], [k[2]] if k[2] else [])[0] for k in cases}
    expect("every row of the cross-examination table settles as documented", got == cases,
           {k: (got[k], cases[k]) for k in cases if got[k] != cases[k]})

    # --- a clean paper: gate passes, design panel, scoring, disputed major
    rc, out, sub2, d2 = new_review(tmp, "heawood-five-colour", "Mathematics Magazine")
    report(d2, "proof", "### F1\nseverity: minor\ntype: logic\nclaim: L1\nlocation: §1\nissue: empty graph\n")
    report(d2, "statement", FATAL.format(n=1).replace("severity: fatal", "severity: major"))
    run(P / "rp.py", "--dir", d2, "xexam", "plan")
    answer(d2, "statement-F1", "verifier", "unclear")
    answer(d2, "statement-F1", "defender", "full")
    rc, out = run(P / "rp.py", "--dir", d2, "xexam", "close")
    expect("unclear verifier + full defence = disputed", rc == 0 and "1 disputed" in out, out)
    rc, out = run(P / "rp.py", "--dir", d2, "verdict")
    v = json.loads((d2 / "verdict.json").read_text())
    expect("no fatal point: gate passes, no total before the design panel", v["gate"] == "pass" and v["score"] is None, out)
    rc, out = run(P / "rp.py", "--dir", d2, "brief", "novelty")
    expect("the design panel can be briefed after the gate", rc == 0 and "novelty" in out, out)
    report(d2, "novelty", "", "rating: 4\n")
    report(d2, "presentation", "### F1\nseverity: presentation\ntype: presentation\nclaim: general\nlocation: Fig 1\n"
           "issue: labels too small\n", "rating: 4\n")
    run(P / "rp.py", "--dir", d2, "xexam", "plan")
    run(P / "rp.py", "--dir", d2, "xexam", "close")
    rc, out = run(P / "rp.py", "--dir", d2, "verdict")
    v = json.loads((d2 / "verdict.json").read_text())
    # soundness 40-6=34, significance 20, presentation 16 -> 70/85 -> 82; a disputed major forces major revision
    expect("scoring: a disputed major costs 6, the total is rescaled, and the decision is major revision",
           v["score"] == 82 and v["decision"] == "major-revision" and v["top_venue"] is False, v)

    # --- staleness and re-review
    (sub2 / "paper.tex").write_text((sub2 / "paper.tex").read_text() + "\n% revised\n")
    rc, out = run(P / "rp.py", "--dir", d2, "manifest")
    expect("a changed file after the review is reported", rc == 1 and "changed paper.tex" in out, out)
    rc, out = run(P / "rp.py", "init", sub2, "--out", Path(tmp) / "rereview", "--previous", d2)
    expect("re-review starts from the previous findings", rc == 0 and "re-review" in out, out)
    rc, out = run(P / "rp.py", "--dir", Path(tmp) / "rereview", "brief", "proof")
    expect("the re-review brief lists only the changed file", "RE-REVIEW" in out and "paper.tex" in out, out)

    # --- Lean scan
    rc, out, sub3, d3 = new_review(tmp, "prime-squares-lean")
    expect("a submission with a .lean file gets the formal seat", "formal" in out, out)
    rc, out = run(P / "lean_scan.py", "--dir", d3)
    expect("lean_scan finds the sorry and puts p>2 next to 3 < p",
           "Squares.lean:5: sorry" in out and "(h : 3 < p) : 24" in out and "p>2" in out, out)

    # --- seeded error and calibration
    key = Path(tmp) / "keys" / "k.json"
    rc, out = run(P / "seed.py", "plant", EX / "borwein-sinc" / "submission", Path(tmp) / "seeded", "--key", key, "--seed", 3)
    k = json.loads(key.read_text()) if key.exists() else {}
    orig = (EX / "borwein-sinc" / "submission" / k.get("file", "paper.tex")).read_text()
    new = (Path(tmp) / "seeded" / k.get("file", "paper.tex")).read_text()
    expect("seed.py changes exactly one place and keeps the key outside the copy",
           rc == 0 and orig != new and not (Path(tmp) / "seeded" / "k.json").exists()
           and len([1 for a, b in zip(orig.splitlines(), new.splitlines()) if a != b]) == 1, out)

    # --- external seat needs consent
    rc, out = run(P / "external.py", "--dir", d, "run", "proof", "--with", "codex")
    expect("external.py refuses to send text without --yes", rc == 1 and "--yes" in out, out)
    rc, out = run(P / "external.py", "--dir", d, "run", "proof", "--with", "codex", "--dry-run")
    expect("external.py --dry-run shows what it would send", rc == 0 and "would run" in out, out)

    # --- the four trial runs, against their keys
    for name in ("kempe-four-colour", "heawood-five-colour", "prime-squares-lean", "borwein-sinc"):
        t = EX / name / "trial"
        rc, out = run(P / "calibrate.py", "--dir", t, "--key", EX / name / "KEY.json")
        expect(f"trial {name}: real errors caught, no false alarm, gate right", rc == 0, out)

print(f"\n{'all passed' if not fails else str(fails) + ' failed'}")
sys.exit(1 if fails else 0)
