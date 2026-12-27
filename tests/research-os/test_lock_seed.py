#!/usr/bin/env python3
"""Self-test for locked statements (ledger.py lock/unlock/restate, goal criteria) and seeded-error trials
(plant.py and its part in the gate). Run: python tests/research-os/test_lock_seed.py (no pytest needed)."""
import json, subprocess, sys, tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
fails = 0


def run(cwd, *args, stdin=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, input=stdin)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    p = tmp / "proj"
    run(tmp, S / "rinit.py", "new", p, "--title", "t")
    T = p / "tools/research-os"
    L, G, P, ST = T / "ledger.py", T / "goal.py", T / "plant.py", T / "state.py"
    keys = tmp / "keys"
    pol = p / "policy.toml"
    pol.write_text(pol.read_text().replace('key_dir = "~/.research-os/seeds"', f'key_dir = "{keys}"'))

    def full_evidence(cid):
        d = p / "evidence" / cid
        d.mkdir(parents=True, exist_ok=True)
        (d / "review.md").write_text("independent review: every line read\n")
        (d / "check.py").write_text("assert 2 + 2 == 4\n")
        (d / "bt.md").write_text("blue team report: open critical 0, open major 0\n")
        run(p, L, "evidence", cid, "--kind", "self-check", "--by", "author-a")
        run(p, L, "evidence", cid, "--kind", "independent-review", "--by", "rev-b", "--artifact", f"evidence/{cid}/review.md")
        run(p, L, "evidence", cid, "--kind", "exact-check", "--by", "author-a", "--artifact", f"evidence/{cid}/check.py")
        return run(p, L, "evidence", cid, "--kind", "blue-team", "--by", "blue-team-x", "--artifact",
                   f"evidence/{cid}/bt.md", "--open-critical", "0", "--open-major", "0")

    # ---------------- locking
    run(p, L, "add", "C1", "--type", "lemma", "--statement", "every graph with property P has at most n edges",
        "--author", "author-a")
    rc, out = run(p, L, "lock", "C1")
    expect("lock records the statement", rc == 0 and "locked" in out, out)
    rc, out = run(p, L, "restate", "C1", "--statement",
                  "every graph with property P has at most n edges if n is sufficiently large", "--why", "stuck")
    expect("a locked statement cannot be restated without an unlock, and the weakening is pointed out",
           rc != 0 and "unlock" in out and "looks weaker" in out, out)

    run(p, L, "add", "C2", "--type", "lemma", "--statement", "the sum is 19 for all n", "--author", "author-a")
    run(p, L, "evidence", "C2", "--kind", "self-check", "--by", "author-a")
    rc, out = run(p, L, "restate", "C2", "--statement", "the sum is 18 for all n", "--why", "x")
    expect("the first evidence locks the statement (the proof has started)", rc != 0 and "locked" in out, out)

    rc, out = run(p, G, "set", "--goal", "prove C3", "--source", "user msg", "--done-when", "claim:C3")
    run(p, L, "add", "C3", "--type", "lemma", "--statement", "the bound holds for every n", "--author", "author-a")
    rc, out = run(p, L, "restate", "C3", "--statement", "the bound holds for every n > 5", "--why", "x")
    expect("a claim the goal names is locked as soon as it is added", rc != 0 and "locked" in out, out)

    (p / "redteam/RT001-C1-unlock.md").write_text("about: C1\nkind: unlock\nverdict: refuse\nchange: weaker\nby: red-team-s1\n")
    rc, out = run(p, L, "unlock", "C1", "--review", "redteam/RT001-C1-unlock.md", "--why", "the proof is stuck at small n")
    expect("an unlock the red team refused is refused", rc != 0 and "did not allow" in out, out)
    (p / "scratch/unlock.md").write_text("about: C1\nkind: unlock\nverdict: allow\nchange: weaker\nby: red-team-s1\n")
    rc, out = run(p, L, "unlock", "C1", "--review", "scratch/unlock.md", "--why", "the proof is stuck at small n")
    expect("an unlock review must be a red-team file", rc != 0 and "redteam" in out, out)
    (p / "redteam/RT002-C1-unlock.md").write_text("about: C1\nkind: unlock\nverdict: allow\nby: red-team-s1\n")
    rc, out = run(p, L, "unlock", "C1", "--review", "redteam/RT002-C1-unlock.md", "--why", "the proof is stuck at small n")
    expect("an unlock review must classify the change", rc != 0 and "change:" in out, out)
    (p / "redteam/RT003-C1-unlock.md").write_text("about: C1\nkind: unlock\nverdict: allow\nchange: weaker\nby: red-team-s1\n")
    rc, out = run(p, L, "unlock", "C1", "--review", "redteam/RT003-C1-unlock.md", "--why", "the proof is stuck at small n")
    expect("a valid unlock is recorded and says what a weaker change costs", rc == 0 and "WEAKENED" in out, out)
    new = "every graph with property P has at most n edges if n is sufficiently large"
    rc, out = run(p, L, "restate", "C1", "--statement", new, "--why", "allowed by RT003")
    expect("one restatement is allowed after the unlock", rc == 0, out)
    rc, out = run(p, L, "restate", "C1", "--statement", new + " and P is hereditary", "--why", "again")
    expect("the new statement is locked in turn", rc != 0 and "locked" in out, out)

    # ---------------- seeded-error trials (and the weakened claim at promotion)
    run(p, L, "add", "T1", "--type", "theorem", "--statement", "the main bound holds", "--author", "author-a")
    full_evidence("T1")
    rc, out = run(p, L, "promote", "T1")
    expect("a theorem is refused before any seeded-error trial of the blue team",
           rc != 0 and "no seeded-error trial" in out, out)
    # the source of a trial is the proof of a claim that is already verified (here the lemma C0)
    run(p, L, "add", "C0", "--type", "lemma", "--statement", "the auxiliary bound holds", "--author", "author-a")
    full_evidence("C0")
    rc, out = run(p, L, "promote", "C0")
    expect("a lemma promotes without a trial", rc == 0, out)
    (p / "evidence/T1/proof.md").write_text("# Proof\n\nStep 1. Since y <= 1, the bound holds for all y in S.\n")
    rc, out = run(p, P, "make", "--claim", "T1", "--source", "evidence/T1/proof.md", "--auto", "sign", "--seed", "3")
    expect("a copy of the proof under review is refused as a trial, with the way out", rc != 0 and "--builtin" in out, out)
    proof = p / "evidence/C0/proof.md"
    proof.write_text("# Proof\n\nStep 1. Since x <= 1 for all x in S, we get f(x) <= 2.\nStep 2. Hence the bound holds.\n")
    rc, out = run(p, P, "make", "--claim", "T1", "--source", "evidence/C0/proof.md", "--auto", "sign", "--seed", "3")
    copy = p / "review/S001/proof.md"
    diff = [a for a, b in zip(proof.read_text().splitlines(), copy.read_text().splitlines()) if a != b] if copy.exists() else []
    expect("make writes a copy with exactly one changed line", rc == 0 and len(diff) == 1, out)
    key = keys / next((x.name for x in keys.iterdir()), "none") if keys.exists() else None
    expect("the key is sealed outside the project, its hash logged",
           key is not None and any(keys.rglob("S001.json")) and not any(p.rglob("S001.json"))
           and "commit" in (p / "log/seeded.jsonl").read_text(), out)
    (p / "blueteam").mkdir(exist_ok=True)
    rep = p / "blueteam/BT009-T1.md"
    rep.write_text("Step 1 of review/S001/proof.md: the inequality on line 3 is reversed, so f(x) <= 2 does not follow.\n")
    rc, out = run(p, P, "score", "S001", "--report", "blueteam/BT009-T1.md", "--found")
    expect("found needs a quote from the report", rc != 0 and "--quote" in out, out)
    rc, out = run(p, P, "score", "S001", "--report", "blueteam/BT009-T1.md", "--found", "--quote", "something it never said")
    expect("the quote must be in the report", rc != 0, out)
    rc, out = run(p, P, "score", "S001", "--report", "blueteam/BT009-T1.md", "--found", "--quote",
                  "the inequality on line 3 is reversed")
    expect("a caught trial is scored and the key revealed", rc == 0 and "caught" in out and "line 3" in out, out)
    ks_ = [run(p, T / "kb.py", "add", "search", "--query", q_, "--where", "arXiv, zbMATH", "--found", "nothing")[1].split()[0]
           for q_ in ("T1 first wording", "T1 second wording")]
    run(p, T / "survey.py", "novelty", "T1", "--searched", ",".join(ks_), "--verdict", "new")
    rc, out = run(p, L, "promote", "T1")
    expect("after a caught trial the theorem can be promoted", rc == 0 and "PROMOTED" in out, out)

    run(p, L, "add", "T2", "--type", "theorem", "--statement", "the second bound holds", "--author", "author-a")
    full_evidence("T2")
    run(p, P, "make", "--claim", "T2", "--source", "evidence/C0/proof.md", "--auto", "quantifier", "--seed", "1")
    rep2 = p / "blueteam/BT010-T2.md"
    rep2.write_text("No issues found. open critical 0, open major 0\n")
    rc, out = run(p, P, "score", "S002", "--report", "blueteam/BT010-T2.md", "--missed")
    expect("a missed trial is scored and says the reviews are not trustworthy", rc == 0 and "not trustworthy" in out, out)
    rc, out = run(p, L, "promote", "T2")
    expect("after a miss, theorems are refused: review not trusted", rc != 0 and "not trusted" in out, out)
    rc, out = run(p, ST, "render")
    expect("STATE.md lists the untrusted review under Blockers", "review not trusted" in (p / "STATE.md").read_text(), out)
    rc, out = run(p, P, "status")
    expect("status shows the miss rate and NOT TRUSTED", "missed 1" in out and "NOT TRUSTED" in out, out)
    run(p, L, "add", "C4", "--type", "lemma", "--statement", "a small lemma", "--author", "author-a")
    full_evidence("C4")
    rc, out = run(p, L, "promote", "C4")
    expect("lemmas are not held up by the trials (no review for every small step)", rc == 0, out)

    run(p, P, "make", "--claim", "T2", "--source", "evidence/C0/proof.md", "--control")
    rep3 = p / "blueteam/BT011-T2.md"
    rep3.write_text("Line 2: this step is wrong.\n")
    rc, out = run(p, P, "score", "S003", "--report", "blueteam/BT011-T2.md", "--found", "--quote", "this step is wrong")
    expect("an alarm on an unchanged copy counts as a false alarm", rc == 0 and "false-alarm" in out, out)

    run(p, P, "make", "--claim", "T2", "--source", "evidence/C0/proof.md", "--auto", "sign", "--seed", "5")
    kf = next(keys.rglob("S004.json"))
    kf.write_text(kf.read_text().replace("sign", "number"))
    rc, out = run(p, P, "score", "S004", "--report", "blueteam/BT011-T2.md", "--missed")
    expect("a key changed after planting cannot be scored", rc != 0 and "changed" in out, out)

    # the built-in proofs: no answer in the project, five different ones before any repeats
    seen = set()
    for i in range(5, 10):
        rc, out = run(p, P, "make", "--claim", "T2", "--builtin")
        f = next((p / f"review/S{i:03d}").glob("*.md"), None)
        seen.add(f.name if f else None)
        ok_ = rc == 0 and f is not None and "error" not in out.split("next:")[0]
        if not ok_:
            break
    expect("--builtin plants a short proof from the skill, a new one each time", ok_ and len(seen) == 5 and None not in seen, out)
    expect("the project holds no copy of the built-in answers", not any(p.rglob("trials.json")))
    k = json.loads(next(keys.rglob("S005.json")).read_text())
    expect("the sealed key says what is wrong", k["kind"] == "builtin" and len(k["what"].split()) > 10, k)

    # weakened claim: stamped, and the goal does not count it
    full_evidence("C1")
    rc, out = run(p, L, "promote", "C1")
    res = (p / "results/C1.md").read_text() if (p / "results/C1.md").exists() else ""
    expect("a weakened claim is stamped WEAKENED with its statement history",
           rc == 0 and "WEAKENED" in res and "Statement history" in res and "at most n edges" in res, out + res)
    q = tmp / "g2"
    run(tmp, S / "rinit.py", "new", q, "--title", "t")
    Lq, Gq = q / "tools/research-os/ledger.py", q / "tools/research-os/goal.py"
    run(q, Lq, "add", "C1", "--type", "lemma", "--statement", "f is bounded for every n", "--author", "author-a")
    run(q, Gq, "set", "--goal", "prove C1", "--source", "user msg", "--done-when", "claim:C1")
    (q / "redteam/RT001-C1-unlock.md").write_text("about: C1\nkind: unlock\nverdict: allow\nchange: weaker\nby: red-team-s1\n")
    run(q, Lq, "unlock", "C1", "--review", "redteam/RT001-C1-unlock.md", "--why", "only large n can be proved now")
    run(q, Lq, "restate", "C1", "--statement", "f is bounded for every n > 100", "--why", "RT001")
    (q / "evidence").mkdir(exist_ok=True)
    p, saved = q, p
    full_evidence("C1")
    p = saved
    run(q, Lq, "promote", "C1")
    rc, out = run(q, Gq, "status")
    expect("a goal that names a claim is not met by its weakened version",
           "weakened" in out and "FAIL" in out, out)

    # the write guard blocks hand edits of the trial log
    rc, out = run(p, T / "guard_writes.py",
                  stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": "echo x >> log/seeded.jsonl"}}))
    expect("guard blocks direct writes to log/seeded.jsonl", rc != 0, out)
    rc, out = run(p, T / "guard_writes.py",
                  stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": "python tools/research-os/plant.py status > /tmp/x"}}))
    expect("guard lets plant.py through", rc == 0, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
