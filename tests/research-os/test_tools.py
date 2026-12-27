#!/usr/bin/env python3
"""Self-test for the research-os scripts. Run: python tests/research-os/test_tools.py (no pytest needed)."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
fails = 0


def run(cwd, *args, stdin=None, env=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, input=stdin,
                       env={**os.environ, **(env or {})})
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:800])


with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    rc, out = run(tmp, S / "rinit.py", "new", p, "--title", "t"); expect("rinit new", rc == 0, out)
    R, L, G = p / "tools/research-os/rlog.py", p / "tools/research-os/ledger.py", p / "tools/research-os/guard_writes.py"
    (p / "scratch/a.txt").write_text("a")
    run(p, R, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(p, R.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    run(p, R, "round", "open", "S01", "--goal", "g")
    rc, out = run(p, R, "attempt", "S01.R01", "--method", "m", "--result", "failed"); expect("failed needs why/lesson", rc != 0, out)
    rc, out = run(p, R, "attempt", "S01.R01", "--method", "m", "--result", "worked"); expect("worked needs evidence", rc != 0, out)
    rc, out = run(p, R, "attempt", "S01.R01", "--method", "m", "--result", "failed", "--why", "w", "--lesson", "l"); expect("failed attempt logged", rc == 0, out)
    (p / "scratch/figures").mkdir(parents=True, exist_ok=True); (p / "scratch/figures/sweep.png").write_bytes(b"png")
    rc, out = run(p, R, "attempt", "S01.R01", "--method", "special case n=2", "--result", "partial", "--why", "w", "--lesson", "l",
                  "--origin", "pattern seen in scratch/figures/sweep.png", "--artifact", "scratch/figures/sweep.png")
    expect("attempt with --origin logged", rc == 0, out)
    run(p, R, "render")
    prov = (p / "log/provenance.md").read_text() if (p / "log/provenance.md").exists() else ""
    expect("provenance.md lists origin and figure", "pattern seen in" in prov and "sweep.png" in prov and "(not recorded)" in prov, prov)
    expect("LOG.md shows origin", "Origin: pattern seen in" in (p / "log/LOG.md").read_text())
    rc, out = run(p, R, "lesson", "--from", "S01.R01.A9", "--text", "x"); expect("lesson needs a real source", rc != 0, out)
    rc, out = run(p, R, "round", "close", "S01.R01", "--summary", "s", "--next", "n"); expect("round close", rc == 0, out)
    rc, out = run(p, R, "check"); expect("log check clean", rc == 0, out)
    ev = p / "log/events.jsonl"; good = ev.read_text()
    ev.write_text(good.replace('"w"', '"edited"')); rc, out = run(p, R, "check"); expect("log tamper detected", rc != 0, out)
    ev.write_text("".join(good.splitlines(True)[1:])); rc, out = run(p, R, "check"); expect("log deletion detected", rc != 0, out)
    ev.write_text(good)

    (p / "evidence/C1").mkdir(parents=True)
    for f in ("x", "y", "bt"):
        (p / f"evidence/C1/{f}.txt").write_text(f)
    run(p, L, "add", "C1", "--type", "computation", "--statement", "S", "--author", "A")
    run(p, L, "evidence", "C1", "--kind", "exact-check", "--by", "A", "--artifact", "evidence/C1/x.txt")
    rc, out = run(p, L, "evidence", "C1", "--kind", "independent-implementation", "--by", "A", "--artifact", "evidence/C1/y.txt")
    expect("author cannot give independent evidence", rc != 0, out)
    run(p, L, "evidence", "C1", "--kind", "independent-implementation", "--by", "B", "--artifact", "evidence/C1/y.txt")
    rc, out = run(p, L, "promote", "C1"); expect("gate refuses without blue team", rc == 2, out)
    run(p, L, "evidence", "C1", "--kind", "blue-team", "--by", "C", "--artifact", "evidence/C1/bt.txt", "--open-critical", "0", "--open-major", "1")
    rc, out = run(p, L, "promote", "C1"); expect("gate refuses open major", rc == 2, out)
    run(p, L, "evidence", "C1", "--kind", "blue-team", "--by", "C", "--artifact", "evidence/C1/bt.txt", "--open-critical", "0", "--open-major", "0")
    rc, out = run(p, L, "promote", "C1"); expect("gate passes", rc == 0 and (p / "results/C1.md").exists(), out)
    (p / "evidence/C2").mkdir()
    (p / "evidence/C2/r.txt").write_text("r")
    run(p, L, "add", "C2", "--type", "lemma", "--statement", "T", "--author", "A", "--depends", "C1")
    run(p, L, "evidence", "C2", "--kind", "self-check", "--by", "A")
    run(p, L, "evidence", "C2", "--kind", "independent-review", "--by", "B", "--artifact", "evidence/C2/r.txt")
    run(p, L, "evidence", "C2", "--kind", "exact-check", "--by", "A", "--artifact", "evidence/C1/x.txt")
    run(p, L, "evidence", "C2", "--kind", "blue-team", "--by", "C", "--artifact", "evidence/C1/bt.txt", "--open-critical", "0", "--open-major", "0")
    rc, out = run(p, L, "promote", "C2"); expect("dependent claim passes", rc == 0, out)
    (p / "evidence/C1/y.txt").write_text("changed")
    rc, out = run(p, L, "check"); expect("changed evidence detected", rc != 0 and "no longer passes" in out, out)
    rc, out = run(p, L, "demote", "C1", "--reason", "evidence changed"); expect("demote", rc == 0, out)
    rc, out = run(p, L, "show", "C2"); expect("dependent suspended", "suspended" in out, out)
    rc, out = run(p, L, "check"); expect("ledger check clean after demote", rc == 0, out)
    with open(p / "results/C2.md", "a") as f:
        f.write("x")
    rc, out = run(p, L, "check"); expect("hand edit of results detected", rc != 0, out)
    run(p, L, "reopen", "C1", "--why", "redo")
    rc, out = run(p, L, "promote", "C1"); expect("reopen voids old evidence", rc == 2, out)
    run(p, L, "add", "C3", "--type", "nonexistence", "--statement", "none", "--author", "A")
    run(p, L, "evidence", "C3", "--kind", "counterexample-search", "--by", "A", "--artifact", "evidence/C1/x.txt")
    rc, out = run(p, L, "promote", "C3"); expect("search alone cannot prove nonexistence", rc == 2, out)

    K = p / "tools/research-os/kb.py"
    rc, out = run(p, K, "check"); expect("kb seeded and clean", rc == 0 and "29 entries" in out, out)
    rc, out = run(p, K, "add", "case", "--title", "t", "--situation", "s", "--tried", "x", "--outcome", "failed",
                  "--why", "w", "--lesson", "l"); expect("kb case needs a source", rc != 0, out)
    rc, out = run(p, K, "add", "case", "--title", "t", "--situation", "s", "--tried", "x", "--outcome", "failed",
                  "--why", "w", "--lesson", "l", "--source", "S09.R01.A1"); expect("kb rejects unknown source", rc != 0, out)
    rc, out = run(p, K, "add", "theorem", "--name", "n", "--statement", "s", "--conclusion", "c",
                  "--applies-when", "a", "--claim", "C2"); expect("kb theorem needs hypotheses", rc != 0, out)
    rc, out = run(p, K, "pending"); expect("kb pending lists the failed attempt", "S01.R01.A1" in out, out)
    rc, out = run(p, K, "pending", "--fields", "--limit", "1")
    expect("kb pending --fields --limit gives one batch with each item's recorded fields",
           "S01.R01.A1" in out and "    why:" in out and "    method:" in out, out)
    rc, out = run(p, K, "add", "case", "--title", "Brute-force enumeration timed out", "--situation", "enumerate all decompositions",
                  "--tried", "naive enumeration", "--outcome", "failed", "--why", "the search space grows exponentially",
                  "--lesson", "reduce by symmetry first",
                  "--source", "S01.R01.A1", "--tag", "search"); expect("kb case added", rc == 0 and "KC001" in out, out)
    rc, out = run(p, K, "brief", "enumerating decompositions is too slow"); expect("kb brief finds a logged case", "KC001" in out, out)
    rc, out = run(p, K, "brief", "symmetry reduction of the search space"); expect("kb brief finds seeds in English", "KM007" in out or "KP001" in out, out)
    rc, out = run(p, K, "add", "theorem", "--name", "T", "--statement", "S", "--hyp", "h", "--conclusion", "c",
                  "--applies-when", "a", "--claim", "C2")
    expect("write chain: an own theorem waits until its claim is verified", rc != 0 and "suspended" in out, out)
    rc, out = run(p, K, "add", "theorem", "--name", "Mantel", "--statement", "e <= n^2/4", "--hyp", "triangle-free",
                  "--conclusion", "c", "--applies-when", "a", "--lit", "Mantel 1907")
    expect("prior work says whether the source itself was read", rc != 0 and "--read-source" in out, out)
    rc, out = run(p, K, "add", "theorem", "--name", "Long", "--statement", " ".join(["word"] * 160), "--hyp", "h",
                  "--conclusion", "c", "--applies-when", "a", "--lit", "Someone 2001", "--read-source", "original")
    expect("prior work: a copied statement over 150 words is refused", rc != 0 and "150 words" in out, out)
    rc, out = run(p, K, "add", "theorem", "--name", "Mantel", "--statement", "e <= n^2/4", "--hyp", "triangle-free",
                  "--conclusion", "c", "--applies-when", "a", "--lit", "Mantel 1907", "--read-source", "cited")
    expect("prior theorem added", rc == 0 and "KT011" in out, out)
    rc, out = run(p, K, "show", "KT011"); expect("kb literature theorem: trust says not checked here", "literature" in out, out)
    lib = Path(tmp) / "lib"
    rc, out = run(p, K, "publish", "KT011", env={"RESEARCH_LIBRARY": str(lib)})
    expect("library refuses an unverified theorem", rc != 0, out)
    rc, out = run(p, K, "publish", "KM007", env={"RESEARCH_LIBRARY": str(lib)})
    expect("library refuses a method that never worked", rc != 0, out)
    run(p, K, "link", "KM007", "worked-in", "S01.R01.A1")
    rc, out = run(p, K, "publish", "KM007", env={"RESEARCH_LIBRARY": str(lib)}); expect("library publish", rc == 0, out)
    rc, out = run(p, K, "search", "symmetry", "--global", env={"RESEARCH_LIBRARY": str(lib)})
    expect("global search reaches the library", "[library]" in out, out)
    run(p, K, "skip", "S01.R01.A2", "--why", "test fixture for --origin")
    rc, out = run(p, K, "pending"); expect("pending empties once distilled", out.strip().startswith("0 item"), out)
    rc, out = run(p, K, "render")
    expect("handbook rendered", rc == 0 and "KC001" in (p / "methodology/HANDBOOK.md").read_text(), out)
    expect("prior and own pages and the project map rendered",
           "KT011" in (p / "methodology/prior/PRIOR.md").read_text() and "KC001" in (p / "methodology/own/OWN.md").read_text()
           and (p / "METHODOLOGY.md").exists(), out)
    pol = p / "policy.toml"; pol.write_text(pol.read_text().replace("consolidate_every = 6", "consolidate_every = 1"))
    rc, out = run(p, R, "round", "open", "S01", "--goal", "enumerate decompositions")
    expect("round open prints the brief", "brief for" in out and "KC001" in out, out)
    run(p, R, "attempt", "S01.R02", "--method", "m2", "--result", "failed", "--why", "w2", "--lesson", "l2")
    rc, out = run(p, R, "round", "close", "S01.R02", "--summary", "s", "--next", "n")
    expect("round close asks for consolidation", "consolidate" in out, out)
    kf = p / "methodology/entries.jsonl"; kgood = kf.read_text()
    kf.write_text(kgood.replace("Brute-force enumeration timed out", "edited title")); rc, out = run(p, K, "check"); expect("kb tamper detected", rc != 0, out)
    kf.write_text(kgood)

    # autonomy tools: credence, prediction, calibration, stuck, analogies
    rc, out = run(p, L, "belief", "C3", "--p", "1.5", "--why", "w"); expect("belief must be a probability", rc != 0, out)
    rc, out = run(p, L, "belief", "C3", "--p", "0.4", "--why", "small cases"); expect("belief recorded", rc == 0 and "never counts as evidence" in out, out)
    rc, out = run(p, L, "status"); expect("status shows credence", "p=0.40" in out, out)
    rc, out = run(p, L, "promote", "C3"); expect("credence never passes a gate", rc == 2, out)
    (p / "evidence/C5").mkdir()
    for f in ("x", "y", "bt"):
        (p / f"evidence/C5/{f}.txt").write_text(f)
    run(p, L, "add", "C5", "--type", "computation", "--statement", "S5", "--author", "A")
    run(p, L, "belief", "C5", "--p", "0.8", "--why", "w")
    run(p, L, "evidence", "C5", "--kind", "exact-check", "--by", "A", "--artifact", "evidence/C5/x.txt")
    run(p, L, "evidence", "C5", "--kind", "independent-implementation", "--by", "B", "--artifact", "evidence/C5/y.txt")
    run(p, L, "evidence", "C5", "--kind", "blue-team", "--by", "C", "--artifact", "evidence/C5/bt.txt", "--open-critical", "0", "--open-major", "0")
    run(p, L, "promote", "C5")
    rc, out = run(p, L, "belief", "C5", "--p", "0.9", "--why", "w"); expect("no credence on a verified claim", rc != 0, out)
    rc, out = run(p, L, "calibration"); expect("ledger calibration Brier score", rc == 0 and "Brier score 0.040" in out, out)
    run(p, R, "round", "open", "S01", "--goal", "g3")
    rc, out = run(p, R, "attempt", "S01.R03", "--method", "m", "--result", "failed", "--why", "w", "--lesson", "l",
                  "--expected", "maybe"); expect("--expected must be a result", rc != 0, out)
    for _ in range(3):
        run(p, R, "attempt", "S01.R03", "--method", "special case n=2", "--result", "failed", "--why", "w", "--lesson", "l",
            "--expected", "worked", "--tag", "move:specialize")
    rc, out = run(p, R, "calibration"); expect("rlog calibration sees optimism", "3 expected to work but did not" in out and "optimistic" in out, out)
    rc, out = run(p, K, "stuck", "S01"); expect("kb stuck ranks next moves", rc == 0 and "Next moves" in out and "C3" in out, out)
    expect("kb stuck skips moves already tried", "[move:specialize]" not in out and "[move:generalize]" in out, out)
    rc, out = run(p, K, "analogies", "symmetry"); expect("kb analogies finds methods", rc == 0 and "KM" in out, out)
    run(p, R, "round", "close", "S01.R03", "--summary", "s", "--next", "n")

    # the write chain: own findings need a verified claim and a red-team significance review that says keep
    own = ["add", "theorem", "--name", "Five", "--statement", "S5 holds for n = 3", "--hyp", "h", "--conclusion", "c",
           "--applies-when", "a", "--claim", "C5"]
    rc, out = run(p, K, *own); expect("write chain: a verified claim still needs the red team", rc != 0 and "--review" in out, out)
    (p / "redteam/RT001-C5.md").write_text("about: C5\nkind: significance\nverdict: log-only\nnew: -\nunlocks: -\n"
                                           "not-routine: it is S3 times a constant\n")
    rc, out = run(p, K, *own, "--review", "RT001"); expect("write chain: verdict log-only keeps it out", rc != 0 and "log-only" in out, out)
    (p / "redteam/RT002-C5.md").write_text("about: C5\nkind: significance\nverdict: keep\nnew: first case beyond n = 2\n"
                                           "unlocks: <what it unlocks>\nnot-routine: needs a new invariant\n")
    rc, out = run(p, K, *own, "--review", "RT002"); expect("write chain: the review must say what it unlocks", rc != 0 and "unlocks" in out, out)
    (p / "redteam/RT003-C5.md").write_text("about: C5\nkind: significance\nverdict: keep\nnew: first case beyond n = 2\n"
                                           "unlocks: the induction step for all n\nnot-routine: needs a new invariant\n")
    rc, out = run(p, K, *own, "--review", "RT003"); expect("write chain: verified claim + keep review -> own theorem", rc == 0 and "KT012" in out, out)
    rc, out = run(p, K, "add", "theorem", "--name", "Five again", "--statement", "S5 holds for n = 7", "--hyp", "h",
                  "--conclusion", "c", "--applies-when", "a", "--claim", "C5", "--review", "RT003")
    expect("a statement that only changes a number is not a new result", rc != 0 and "KT012" in out, out)
    rc, out = run(p, K, "add", "search", "--query", "S5 small n", "--where", "arXiv", "--found", "nothing relevant")
    expect("a literature search is recorded", rc == 0 and "KS001" in out, out)
    rc, out = run(p, K, "prior", "S5 small cases"); expect("kb prior finds the earlier search before a new one", "KS001" in out, out)
    run(p, K, "render")
    expect("own page shows the review and what it unlocks",
           "RT003" in (p / "methodology/own/OWN.md").read_text() and "induction step" in (p / "METHODOLOGY.md").read_text())

    env = {"CLAUDE_PROJECT_DIR": str(p)}
    def hook(tool, **inp):
        return run(p, G, stdin=json.dumps({"tool_name": tool, "tool_input": inp}), env=env)[0]
    expect("hook blocks Write to results", hook("Write", file_path=str(p / "results/C9.md"), content="x") == 2)
    expect("hook blocks Edit of the log", hook("Edit", file_path=str(p / "log/events.jsonl")) == 2)
    expect("hook blocks shell write to ledger", hook("Bash", command="echo x >> ledger/claims.jsonl") == 2)
    expect("hook allows ledger.py", hook("Bash", command="python3 tools/research-os/ledger.py status") == 0)
    expect("hook blocks Write to the kb", hook("Write", file_path=str(p / "methodology/entries.jsonl"), content="x") == 2)
    expect("hook blocks Write to the project map", hook("Write", file_path=str(p / "METHODOLOGY.md"), content="x") == 2)
    expect("hook allows kb.py", hook("Bash", command="python3 tools/research-os/kb.py add case > /dev/null") == 0)
    expect("hook allows scratch", hook("Write", file_path=str(p / "scratch/n.md"), content="x") == 0)
    (p / "data/raw/d.csv").write_text("1")
    expect("hook protects raw data", hook("Edit", file_path=str(p / "data/raw/d.csv")) == 2)

    a = Path(tmp) / "old"; (a / "src").mkdir(parents=True); (a / "src/x.py").write_text("1"); (a / "README.md").write_text("mine")
    rc, out = run(tmp, S / "rinit.py", "adopt", a, "--title", "t")
    expect("adopt keeps existing files", rc == 0 and (a / "README.md").read_text() == "mine" and (a / "IMPORT-INVENTORY.md").exists(), out)
    rc, out = run(tmp, S / "rinit.py", "new", a, "--title", "t"); expect("new refuses a non-empty folder", rc != 0, out)

    lt = Path(tmp) / "lean"; lt.mkdir()
    LA = S / "lean_audit.py"
    (lt / "A.lean").write_text("theorem t (n : Nat) (h : 0 < n) : n ≠ 0 := by omega\n-- sorry in a comment\n"
                               "theorem t_witness : ∃ n : Nat, 0 < n := ⟨1, by decide⟩\n")
    rc, out = run(lt, LA, "scan", "."); expect("lean scan clean file", rc == 0, out)
    (lt / "B.lean").write_text("theorem u : 1 = 1 := by sorry\naxiom bad : False\n")
    rc, out = run(lt, LA, "scan", "."); expect("lean scan finds sorry and axiom", rc != 0 and out.count("ERROR") == 2, out)
    (lt / "B.lean").unlink()
    (lt / "C.lean").write_text('macro "omega" : tactic => `(tactic| decide)\nset_option autoImplicit true\n'
                               "theorem z : 2 = 2 := by decide +native\n#eval 1\n"
                               "run_cmd Lean.modifyEnv id\ninitialize pure ()\nset_option debug.skipKernelTC true\n")
    rc, out = run(lt, LA, "scan", "C.lean")
    expect("lean scan finds tactic macro, autoImplicit, native, #eval, env hack, initialize, kernel option",
           rc != 0 and all(k in out for k in ("syntax extension", "autoImplicit true", "native_decide",
                                               "code execution", "environment hacking", "initialize", "kernel / debug")), out)
    (lt / "C.lean").unlink()
    for nm, body in [("v1", "(n : Nat) : True := trivial"), ("v2", "(h : False) : 1 = 2 := h.elim"),
                     ("v3", "(P : Prop) (h : P) : P := h"), ("v4", "(n : Nat) (h : 0 = 1) : n = 5 := by omega"),
                     ("v5", "(n : Nat) : n + 0 = n + 0 := rfl")]:
        (lt / "V.lean").write_text(f"theorem {nm} {body}\n")
        rc, out = run(lt, LA, "freeze", "V.lean", nm, "--claim", "C1", "--reviewed-by", "B", "--no-hypotheses")
        expect(f"lean refuses to freeze vacuous statement {nm}", rc != 0 and "may prove nothing" in out, out)
    (lt / "V.lean").unlink()
    rc, out = run(lt, LA, "freeze", "A.lean", "t", "--claim", "C1", "--reviewed-by", "B")
    expect("lean freeze needs a witness or --no-hypotheses", rc != 0, out)
    rc, out = run(lt, LA, "freeze", "A.lean", "t", "--claim", "C1", "--reviewed-by", "B", "--witness", "t_witness")
    expect("lean freeze with witness", rc == 0, out)
    rc, out = run(lt, LA, "statements"); expect("lean statements ok", rc == 0, out)
    (lt / "D.lean").write_text("def myrank (n : Nat) : Nat := n\ninstance : Add Bool := ⟨xor⟩\n")
    (lt / "E.lean").write_text("theorem e (n : Nat) (h : 0 < n) : myrank n = n := rfl\n"
                               "theorem e_w : ∃ n : Nat, 0 < n := ⟨1, by decide⟩\n")
    run(lt, LA, "freeze", "E.lean", "e", "--claim", "C2", "--reviewed-by", "B", "--witness", "e_w")
    rc, out = run(lt, LA, "statements")
    expect("lean statement using an unfrozen local definition fails", rc != 0 and "myrank" in out, out)
    rc, out = run(lt, LA, "scan", "D.lean"); expect("lean local instance needs review", rc != 0 and "REVIEW" in out, out)
    run(lt, LA, "freeze-file", "D.lean", "--claim", "C2", "--reviewed-by", "B", "--reason", "defs checked")
    rc, out = run(lt, LA, "statements"); expect("lean reviewed definitions file accepted", rc == 0, out)
    rc, out = run(lt, LA, "scan", "D.lean"); expect("lean instance in reviewed file ok", rc == 0, out)
    (lt / "D.lean").write_text("def myrank (n : Nat) : Nat := 0\ninstance : Add Bool := ⟨xor⟩\n")
    rc, out = run(lt, LA, "statements"); expect("lean reviewed file drift detected", rc != 0 and "DRIFT" in out, out)
    (lt / "A.lean").write_text("theorem t (n : Nat) (h : 1 < n) : n ≠ 0 := by omega\n"
                               "theorem t_witness : ∃ n : Nat, 0 < n := ⟨1, by decide⟩\n")
    rc, out = run(lt, LA, "statements"); expect("lean statement drift detected", rc != 0 and "DRIFT" in out, out)
    (lt / "lakefile.toml").write_text('name = "f"\n[[require]]\nname = "mathlib"\nrev = "v4.37.0"\n')
    (lt / "lean-toolchain").write_text("leanprover/lean4:v4.37.0\n")
    (lt / "lake-manifest.json").write_text(json.dumps({"packages": [
        {"name": "mathlib", "type": "git", "url": "https://github.com/leanprover-community/mathlib4", "rev": "a"},
        {"name": "batteries", "type": "git", "url": "https://github.com/leanprover-community/batteries", "rev": "b"},
        {"name": "shady", "type": "git", "url": "https://github.com/someone/shady", "rev": "c"}]}))
    rc, out = run(lt, LA, "deps")
    expect("lean deps rejects unknown package and autoImplicit not off",
           rc != 0 and "'shady'" in out and "autoImplicit" in out, out)
    (lt / "lakefile.toml").write_text('name = "f"\n[leanOptions]\nautoImplicit = false\n[[require]]\n'
                                      'name = "mathlib"\nrev = "v4.37.0"\n')
    (lt / "policy.toml").write_text('[lean]\nextra_packages = [ { name = "shady", approved_by = "user", reason = "r" } ]\n')
    rc, out = run(lt, LA, "deps"); expect("lean deps accepts a package the user approved", rc == 0, out)
    (lt / "F.lean").write_text("import Mathlib.Data.Nat.Basic\nimport Random.Lib\n")
    rc, out = run(lt, LA, "deps"); expect("lean deps rejects imports from elsewhere", rc != 0 and "Random.Lib" in out, out)
    if not shutil.which("lake"):
        rc, out = run(lt, LA, "verify", "--report", "r.txt")
        expect("lean verify fails without a compiler", rc != 0 and "NOT COMPILED" in out
               and (lt / "r.txt").read_text().strip().endswith("lean_audit verify: FAIL"), out)

    ns = Path(tmp) / "leanns"; ns.mkdir()
    (ns / "N.lean").write_text("namespace Foo\ntheorem k (n : Nat) : n + 0 = n := rfl\nend Foo\n"
                               "namespace Bar.Baz\nsection\ntheorem k (n : Nat) : 0 + n = n := by omega\nend\n"
                               "end Bar.Baz\ntheorem top (n : Nat) : n * 1 = n := by omega\n")
    rc, out = run(ns, LA, "freeze", "N.lean", "k", "--claim", "C1", "--reviewed-by", "B", "--no-hypotheses")
    expect("lean freeze refuses a name that fits two declarations", rc != 0 and "Foo.k" in out and "Bar.Baz.k" in out, out)
    rc, out = run(ns, LA, "freeze", "N.lean", "Bar.Baz.k", "--claim", "C1", "--reviewed-by", "B", "--no-hypotheses")
    rc2, out2 = run(ns, LA, "freeze", "N.lean", "top", "--claim", "C1", "--reviewed-by", "B", "--no-hypotheses")
    keys = set(json.loads((ns / "STATEMENTS.lock").read_text())["decls"])
    expect("lean freeze records fully qualified names", rc == 0 and rc2 == 0 and keys == {"Bar.Baz.k", "top"}, out + out2)
    rc, out = run(ns, LA, "statements"); expect("lean statements finds qualified names", rc == 0, out)
    import importlib.util
    spec = importlib.util.spec_from_file_location("lean_audit", LA)
    la = importlib.util.module_from_spec(spec); spec.loader.exec_module(la)
    log_old = "warning: A.lean:3:8: declaration uses 'sorry'"
    log_new = "warning: A.lean:3:8: declaration uses `sorry`"
    pat = r"declaration uses ['`]sorry['`]"
    expect("lean build log check reads both sorry warning styles",
           bool(re.search(pat, log_old)) and bool(re.search(pat, log_new)) and pat in LA.read_text())
    expect("lean namespace tracking", la.namespace_at("namespace A.B\nsection S\nend S\nnamespace C\nend C\nX", 60)
           == ["A", "B"])

    run(p, L, "add", "C90", "--type", "lemma", "--statement", "s", "--author", "A")
    (p / "evidence/C90").mkdir(parents=True, exist_ok=True)
    (p / "evidence/C90/lean.txt").write_text("lean_audit verify: FAIL\n")
    rc, out = run(p, L, "evidence", "C90", "--kind", "formal", "--by", "A", "--artifact", "evidence/C90/lean.txt")
    expect("ledger refuses formal evidence without a passing verify report", rc != 0 and "verify" in out, out)
    (p / "evidence/C90/lean.txt").write_text("# lean_audit verify report\nclaims: C89, C90\nlean_audit verify: PASS\n")
    rc, out = run(p, L, "evidence", "C90", "--kind", "formal", "--by", "A", "--artifact", "evidence/C90/lean.txt")
    expect("ledger accepts formal evidence with a passing verify report", rc == 0, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
