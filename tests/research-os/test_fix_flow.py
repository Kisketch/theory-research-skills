#!/usr/bin/env python3
"""Self-test for the path from a review with a real issue to a promoted theorem: the fix is made in place, one narrow
re-review carries the claim's other checks to the new text, nothing blocks the agent on the way, and a proof that
changed without being read again still does not pass. Also: which evidence is frozen, how a frozen file edited by
mistake is put back, the Stop hook's caps for kept files, and a known theorem proved here on purpose.
Run: python tests/research-os/test_fix_flow.py (no pytest needed)."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
fails = 0


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:1200])


PROOF = "# Proof\n\n" + "\n".join(
    f"Step {i}. For every edge number {i} of the graph the bound of the previous step gives a contribution of at most n "
    f"over two, by the counting argument of the lemma applied to the pair of end points and their common neighbours."
    for i in range(1, 9)) + "\n"

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    env = {**os.environ, "HOME": str(tmp / "home")}
    (tmp / "home").mkdir()

    def run(*args, stdin=None, cwd=None):
        r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd or p, capture_output=True, text=True, env=env,
                           input=stdin)
        return r.returncode, r.stdout + r.stderr

    p = tmp / "proj"
    run(S / "rinit.py", "new", p, "--title", "t", cwd=tmp)
    T = p / "tools/research-os"
    L, R, G, K, ST, SV, P, RV = (T / f"{x}.py" for x in ("ledger", "rlog", "goal", "keep", "state", "survey", "plant", "reviews"))
    (p / "blueteam").mkdir(exist_ok=True)

    def claim(cid, stmt, typ="theorem"):
        d = p / "evidence" / cid
        d.mkdir(parents=True, exist_ok=True)
        (d / "proof.md").write_text(PROOF)
        (d / "check.py").write_text("assert 2 + 2 == 4\n")
        run(L, "add", cid, "--type", typ, "--statement", stmt, "--author", "explorer")
        run(L, "evidence", cid, "--kind", "self-check", "--by", "explorer", "--artifact", f"evidence/{cid}/proof.md")
        run(L, "evidence", cid, "--kind", "exact-check", "--by", "explorer", "--artifact", f"evidence/{cid}/check.py")
        return d / "proof.md"

    def report(cid, n, kind, crit, major, *more):
        f = p / f"blueteam/{n}-{cid}.md"
        f.write_text(f"# {n}: {cid}\nStep 4: the common neighbours are counted twice.\nopen critical {crit}, open major {major}\n")
        return run(L, "evidence", cid, "--kind", kind, "--by", f"{kind}-{n}", "--artifact", f.relative_to(p),
                   "--open-critical", crit, "--open-major", major, *more)

    def novelty(cid, *more):
        return run(SV, "novelty", cid, "--search", f"{cid} first words | arXiv | nothing", "--search",
                   f"{cid} other words | zbMATH | nothing", *(more or ("--verdict", "new")))

    def trial(cid):
        rc, out = run(P, "make", "--claim", cid, "--builtin")
        sid = out.split(":")[0]
        (p / f"blueteam/trial-{sid}.md").write_text(f"review/{sid}: the hypothesis does not give this step.\n")
        run(P, "score", sid, "--report", f"blueteam/trial-{sid}.md", "--found", "--quote", "does not give this step")

    rc, out = run(G, "set", "--goal", "prove the bound", "--source", "chat", "--done-when", "the bound is proved :: claim:T1 = verified", "--done-when", "the paper is written :: file:paper/main.pdf")
    expect("the goal is recorded", rc == 0, out)
    run(R, "step", "open", "S01", "--title", "bound", "--goal", "prove the bound")
    rc, out = run(SV, "step", "S01", "--search", "edge bound | arXiv | nothing close", "--search",
                  "triangle-free edges | zbMATH | Mantel only", "--verdict", "new", "--reuse", "none: nothing applies")
    expect("one command records two searches and the survey of a step", rc == 0 and "survey S01: new" in out
           and '"KS002"' in (p / "methodology/entries.jsonl").read_text(), out)
    rc, out = run(SV, "step", "S01", "--search", "no separator here", "--verdict", "new", "--reuse", "none: nothing")
    expect("a search without its place and result is refused", rc != 0 and "query | where" in out, out)
    run(R, "round", "open", "S01", "--goal", "count edges")
    run(R, "attempt", "S01.R01", "--method", "double counting", "--result", "worked", "--evidence", "proof.md")

    # ---- both reviewers read the first text; one finds a real gap
    proof = claim("T1", "a graph with property P on n vertices has at most n^2/4 edges")
    rc, out = report("T1", "BT001", "blue-team", 0, 1)
    expect("the review records which proof it read", "read: evidence/T1/proof.md" in out, out)
    report("T1", "IR001", "independent-review", 0, 0)
    rc, out = run(R, "round", "close", "S01.R01", "--summary", "first proof, one gap found", "--next", "fix step 4")
    expect("closing a round also renders the log", rc == 0 and "double counting" in (p / "log/LOG.md").read_text(), out)

    # ---- the author fixes the step in place
    proof.write_text(PROOF.replace("Step 4. For every", "Step 4. Counting each common neighbour once, for every"))
    rc, out = run(K, "check")
    expect("a proof corrected before its claim is verified is not flagged as damage", rc == 0 and "K2" not in out, out)
    rc, out = run(ST, "start")
    expect("and a session starts without a FAIL line", rc == 0 and "FAIL" not in out, out)
    rc, out = run(L, "promote", "T1")
    expect("the fixed proof is not promoted before anyone read the fix",
           rc == 2 and "changed after this evidence" in out, out)
    rc, out = run(L, "changes", "T1")
    expect("the re-reviewer gets just the changed lines", rc == 0 and "+Step 4. Counting each common neighbour once" in out
           and "Step 8." not in out and "BT001" not in out.splitlines()[-1], out)
    rc, out = report("T1", "BT002", "blue-team", 0, 0)
    novelty("T1")
    trial("T1")
    rc, out = run(L, "promote", "T1")
    expect("one re-review of the fix is enough: the earlier self-check and independent review carry over",
           rc == 0 and "PROMOTED" in out, out)
    n_ir = sum('"ev_kind": "independent-review"' in x or '"ev_kind":"independent-review"' in x
               for x in (p / "ledger/claims.jsonl").read_text().splitlines())
    expect("no second independent review was needed", n_ir == 1, n_ir)

    # ---- once verified, the proof is frozen; a mistaken edit can be put back and is not lost
    run(K, "snapshot")
    fixed = proof.read_text()
    proof.write_text(fixed + "\nAn afterthought.\n")
    rc, out = run(K, "check")
    expect("evidence of a verified claim is frozen", rc == 1 and "[K2]" in out and "proof.md" in out, out)
    rc, out = run(K, "restore", "evidence/T1/proof.md")
    expect("restore puts the recorded text back", rc == 0 and proof.read_text() == fixed, out)
    rc, out = run(K, "history", "evidence/T1/proof.md")
    rc2, out2 = run(K, "check")
    expect("the mistaken text stays in the store and the project is clean again",
           out.count("bytes") >= 3 and rc2 == 0, out + out2)

    (p / "blueteam/README.md").write_text("the template's text, renewed by rinit.py upgrade\n")
    rep = p / "blueteam/BT001-T1.md"
    was = rep.read_text()
    rep.write_text(was + "added later\n")
    rc, out = run(K, "check")
    expect("a report is frozen, the README of its folder is not", "BT001-T1.md" in out and "blueteam/README.md" not in out, out)
    rep.write_text(was)

    # ---- a clean review does not cover a later unread change
    proof2 = claim("L2", "every vertex of the graph has at most n/2 neighbours", "lemma")
    report("L2", "BT003", "blue-team", 0, 0, "--also", "independent-review")
    proof2.write_text(PROOF.replace("at most n over two", "at most n", 1))
    rc, out = run(L, "promote", "L2")
    expect("a proof changed after a clean review is refused", rc == 2 and "changed after this evidence" in out, out)
    rc, out = report("L2", "BT004", "blue-team", 0, 0)
    rc, out = run(L, "promote", "L2")
    expect("until the change is read", rc == 0, out)

    # ---- a rewrite is not a fix
    proof3 = claim("T3", "the bound is attained only by balanced graphs")
    report("T3", "BT005", "blue-team", 0, 1)
    report("T3", "IR005", "independent-review", 0, 0)
    proof3.write_text("# Proof\n\nA different argument by induction on the number of parts, with new notation everywhere.\n"
                      + "\n".join(f"Case {i}: remove part {i} and apply the hypothesis to what remains of it." for i in range(9)))
    rc, out = report("T3", "BT006", "blue-team", 0, 0)
    expect("a rewritten proof does not carry the independent review over, and the tool says so",
           "not carried over" in out, out)
    novelty("T3")
    rc, out = run(L, "promote", "T3")
    expect("the rewritten theorem needs its independent review again", rc == 2 and "independent-review" in out, out)

    # ---- an independent review that found the gap counts after the re-review
    proof4 = claim("T4", "the bound holds for multigraphs with loops removed")
    report("T4", "BT007", "blue-team", 0, 0)
    report("T4", "IR007", "independent-review", 0, 1)
    novelty("T4")
    rc, out = run(L, "promote", "T4")
    expect("an independent review with an open issue blocks", rc == 2 and "left open issues" in out, out)
    proof4.write_text(PROOF.replace("Step 2. For every", "Step 2. Loops being removed, for every"))
    report("T4", "BT008", "blue-team", 0, 0)
    rc, out = run(L, "promote", "T4")
    expect("after the fix is re-reviewed it counts, with no second independent session", rc == 0, out)

    # ---- the re-review never runs out of budget; new reviews do
    for i in range(4):
        (p / f"blueteam/IR1{i}.md").write_text("read\n")
        run(L, "add", f"C1{i}", "--type", "lemma", "--statement", f"auxiliary fact number {i}", "--author", "explorer")
        run(L, "evidence", f"C1{i}", "--kind", "independent-review", "--by", "ir", "--artifact", f"blueteam/IR1{i}.md")
    ask = lambda kind: run(RV, "hook", stdin=json.dumps({"tool_name": "Task", "cwd": str(p),
                                                         "tool_input": {"subagent_type": kind}}))
    expect("at the limit a new blue-team session is refused", ask("blue-team")[0] == 2)
    expect("the narrow re-review of a fix is not", ask("recheck")[0] == 0)

    # ---- a known theorem, proved or formalized here on purpose
    claim("T5", "a triangle-free graph on n vertices has at most n^2/4 edges")
    report("T5", "BT009", "blue-team", 0, 0)
    report("T5", "IR009", "independent-review", 0, 0)
    novelty("T5", "--verdict", "known", "--known-in", "Mantel 1907")
    rc, out = run(L, "promote", "T5")
    expect("a known theorem is sent to the literature by default, and the way out is named",
           rc == 2 and "already known" in out and "--still" in out, out)
    novelty("T5", "--verdict", "known", "--known-in", "Mantel 1907", "--still", "the goal is a formal proof of it")
    rc, out = run(L, "promote", "T5")
    txt = (p / "results/T5.md").read_text() if (p / "results/T5.md").exists() else ""
    expect("with a reason it is promoted and stamped as known", rc == 0 and "KNOWN RESULT (Mantel 1907)" in txt, out + txt)

    # ---- the Stop hook: a lost file sends the agent back, but not for ever
    (p / "formal").mkdir(exist_ok=True)
    (p / "formal/A.lean").write_text("theorem a : 1 = 1 := rfl\n")
    run(K, "snapshot")
    (p / "formal/A.lean").unlink()
    stop = lambda: run(T / "stop_gate.py", stdin=json.dumps({"session_id": "s1", "cwd": str(p)}))[1]
    first = stop()
    expect("a missing Lean file sends the agent back with the command that restores it",
           '"block"' in first and "restore --missing" in first, first)
    more = [stop() for _ in range(3)]
    expect("with no new work the hook lets go after max_idle_blocks = 3",
           ['"block"' in x for x in more] == [True, True, False], more)
    expect("and the stall is on record", "goal_stall" in (p / "log/events.jsonl").read_text())
    rc, out = run(G, "pause", "--reason", "safety-stop", "--detail", "a permission was denied")
    expect("a safety stop always ends the session", rc == 0 and '"block"' not in stop(), out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
