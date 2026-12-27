#!/usr/bin/env python3
"""Self-test for fewer, batched reviews: bundle reports, one session for lemma-sized claims, the fix-loop stop,
a synthesis review only when there is something to generalize, shorter red-team re-reviews. Each check that
something is now cheaper is paired with a check that the error the old flow caught is still caught.
Run: python tests/research-os/test_review.py (no pytest needed)."""
import json, subprocess, sys, tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
fails = 0


def run(cwd, *args):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:900])


def evidence_count(p, cid, kind):
    led = p / "ledger/claims.jsonl"
    return sum(1 for ln in led.read_text().splitlines()
               if ln.strip() and json.loads(ln).get("id") == cid and json.loads(ln).get("ev_kind") == kind)


with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    run(tmp, S / "rinit.py", "new", p, "--title", "t")
    # these checks open many failed probes on one step on purpose; the probe limit is tested in test_bets.py
    pol = p / "policy.toml"
    pol.write_text(pol.read_text().replace("max_probes_per_step = 4", "max_probes_per_step = 0")
                   .replace("max_rounds_without_progress = 8", "max_rounds_without_progress = 0")
                   # statement locks and seeded-error trials are tested in test_lock_seed.py
                   .replace("lock_statements = true", "lock_statements = false")
                   .replace('required_for = ["theorem"]', "required_for = []"))
    T = p / "tools/research-os"
    L, R, G, B, ST = T / "ledger.py", T / "rlog.py", T / "generalize.py", T / "bets.py", T / "state.py"
    pol = (p / "policy.toml").read_text()
    expect("new projects get the [review] section and the batched cadence",
           "[review]" in pol and "max_fix_rounds = 1" in pol and "free_rounds = 2" in pol
           and "consolidate_every = 6" in pol and "review_every = 6" in pol, pol[-900:])

    (p / "evidence/B").mkdir(parents=True)
    (p / "evidence/B/check.py").write_text("assert 2 + 2 == 4\n")
    (p / "blueteam/BT001-C3.md").write_text("# BT001: C3 with the lemmas C1, C2 it uses; every line read\n")
    for cid, typ, stmt in (("C1", "lemma", "Every 2x2 block of T has rank at most 2"),
                           ("C2", "lemma", "The flattening of T along mode 1 has rank 4"),
                           ("C3", "theorem", "T has border rank exactly 7")):
        run(p, L, "add", cid, "--type", typ, "--author", "A", "--statement", stmt)
        run(p, L, "evidence", cid, "--kind", "self-check", "--by", "A")
        run(p, L, "evidence", cid, "--kind", "exact-check", "--by", "A", "--artifact", "evidence/B/check.py")

    # ---- one bundle report instead of one review per claim
    rc, out = run(p, L, "evidence", "C1,C2,A", "--kind", "blue-team", "--by", "A", "--artifact", "blueteam/BT001-C3.md",
                  "--open-critical", "0", "--open-major", "0")
    expect("a bundle naming an unknown claim is refused", rc != 0 and "no claim A" in out, out)
    rc, out = run(p, L, "evidence", "C1,C2", "--kind", "blue-team", "--by", "A", "--artifact", "blueteam/BT001-C3.md",
                  "--open-critical", "0", "--open-major", "0")
    expect("the author cannot review a bundle of their own claims, and nothing is half-recorded",
           rc != 0 and evidence_count(p, "C1", "blue-team") == 0, out)
    rc, out = run(p, L, "evidence", "C1,C2,C3", "--kind", "blue-team", "--by", "bt-1", "--artifact",
                  "blueteam/BT001-C3.md", "--open-critical", "0", "--open-major", "0", "--also", "independent-review")
    expect("--also is refused when the bundle holds a theorem (theorems need two separate sessions)",
           rc != 0 and "C3" in out and "two separate sessions" in out and evidence_count(p, "C1", "blue-team") == 0, out)
    rc, out = run(p, L, "evidence", "C1,C2", "--kind", "blue-team", "--by", "bt-1", "--artifact",
                  "blueteam/BT001-C3.md", "--open-critical", "0", "--open-major", "0", "--also", "independent-review")
    expect("one session records blue-team and independent-review for each lemma of the bundle",
           rc == 0 and all(evidence_count(p, c, k) == 1 for c in ("C1", "C2")
                           for k in ("blue-team", "independent-review")), out)
    rc, out = run(p, L, "evidence", "C3", "--kind", "blue-team", "--by", "bt-1", "--artifact", "blueteam/BT001-C3.md",
                  "--open-critical", "0", "--open-major", "0")
    rc, out = run(p, L, "promote", "C1")
    expect("a lemma promotes on the bundle report", rc == 0, out)
    rc, out = run(p, L, "promote", "C3")
    expect("the theorem still needs its own independent review: refused", rc == 2 and "independent-review" in out, out)
    (p / "blueteam/IR001-C3.md").write_text("# IR001: C3 read line by line\n")
    run(p, L, "evidence", "C3", "--kind", "independent-review", "--by", "ir-1", "--artifact", "blueteam/IR001-C3.md")
    rc, out = run(p, L, "promote", "C2")
    ks_ = [run(p, T / "kb.py", "add", "search", "--query", q_, "--where", "arXiv, zbMATH", "--found", "nothing")[1].split()[0]
           for q_ in ("C3 first wording", "C3 second wording")]
    run(p, T / "survey.py", "novelty", "C3", "--searched", ",".join(ks_), "--verdict", "new")
    rc, out = run(p, L, "promote", "C3")
    expect("with the second session the theorem promotes", rc == 0, out)

    # ---- a change after the bundle review voids only that claim's evidence
    for cid, stmt in (("C4", "The 3x3 minors of M vanish"), ("C5", "M has rank 2 over every field")):
        run(p, L, "add", cid, "--type", "lemma", "--author", "A", "--statement", stmt)
        run(p, L, "evidence", cid, "--kind", "self-check", "--by", "A")
        run(p, L, "evidence", cid, "--kind", "exact-check", "--by", "A", "--artifact", "evidence/B/check.py")
    (p / "blueteam/BT002.md").write_text("# BT002: C4, C5\n")
    run(p, L, "evidence", "C4,C5", "--kind", "blue-team", "--by", "bt-2", "--artifact", "blueteam/BT002.md",
        "--open-critical", "0", "--open-major", "0", "--also", "independent-review")
    run(p, L, "restate", "C5", "--statement", "M has rank 2 over every field of characteristic not 2", "--why", "char 2 fails")
    rc5, out5 = run(p, L, "promote", "C5")
    rc4, out4 = run(p, L, "promote", "C4")
    expect("a restated claim from a bundle loses its review (old flow caught this too)", rc5 == 2, out5)
    expect("the other claim of the bundle keeps its review", rc4 == 0, out4)

    # ---- a report with open issues does not count as an independent review
    run(p, L, "add", "C6", "--type", "lemma", "--author", "A", "--statement", "The kernel of phi is spanned by v")
    run(p, L, "evidence", "C6", "--kind", "self-check", "--by", "A")
    run(p, L, "evidence", "C6", "--kind", "exact-check", "--by", "A", "--artifact", "evidence/B/check.py")
    (p / "blueteam/BT003-C6.md").write_text("# BT003\n")
    rc, out = run(p, L, "evidence", "C6", "--kind", "blue-team", "--by", "bt-3", "--artifact", "blueteam/BT003-C6.md",
                  "--open-critical", "0", "--open-major", "1", "--also", "independent-review")
    expect("--also with an open major: the independent review does not count until a re-review leaves nothing open",
           evidence_count(p, "C6", "independent-review") == 1 and "does not count until" in out, out)
    rc, out = run(p, L, "promote", "C6")
    expect("and the gate refuses the claim, as before", rc == 2, out)

    # ---- the fix loop stops after max_fix_rounds re-reviews and says so
    (p / "blueteam/BT004-C6.md").write_text("# BT004\n")
    run(p, L, "evidence", "C6", "--kind", "blue-team", "--by", "bt-4", "--artifact", "blueteam/BT004-C6.md",
        "--open-critical", "0", "--open-major", "1")
    rc, out = run(p, ST, "render")
    card = (p / "STATE.md").read_text()
    expect("after 1 re-review with an open major the state card tells the agent to stop the fix loop",
           "C6: 2 blue-team reports" in card and "stop the fix loop" in card, card)
    (p / "blueteam/BT005-C6.md").write_text("# BT005\n")
    rc, out = run(p, L, "evidence", "C6", "--kind", "blue-team", "--by", "bt-5", "--artifact", "blueteam/BT005-C6.md",
                  "--open-critical", "0", "--open-major", "0")
    expect("and the ledger records no third report on the same statement", rc != 0 and "no further fix round" in out, out)
    rc, out = run(p, L, "promote", "C6")
    expect("the stopped claim is still not promoted", rc == 2, out)

    # ---- synthesis review only when there is something to generalize
    run(p, R, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(p, R.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    out = ""
    methods = ["Gaussian elimination", "Groebner basis", "flattening ranks", "substitution method",
               "border degeneration", "random search"]
    for i in range(1, 7):
        run(p, R, "round", "open", "S01", "--goal", f"case {i}")
        run(p, R, "attempt", f"S01.R0{i}", "--method", methods[i - 1], "--result", "failed",
            "--why", "w", "--lesson", "l")
        rc, out = run(p, R, "round", "close", f"S01.R0{i}", "--summary", "s", "--next", "n")
    expect("6 rounds with no family and no repeated method: no synthesis reminder", "synthesis:" not in out, out)
    rc, out = run(p, G, "due")
    expect("generalize.py due says why", rc == 1 and "nothing new to generalize" in out, out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
