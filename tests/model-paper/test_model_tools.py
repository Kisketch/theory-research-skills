#!/usr/bin/env python3
"""Self-test for datasheet.py and decision_audit.py. Run: python tests/model-paper/test_model_tools.py"""
import json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[2]
PKG = REPO / "research-os"   # the one installable skill
MOD = PKG / "modules"
DS = MOD / "model-paper" / "scripts" / "datasheet.py"
DA = MOD / "model-paper" / "scripts" / "decision_audit.py"
EX = MOD / "model-paper" / "examples" / "suppliers"
PRIM = "example-bench.org,supplier-a.example.com,supplier-b.example.com,supplier-c.example.com"
fails = 0


def run(*args, cwd=None):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:900])


with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    # ------------------------------------------------------------ datasheet.py
    rc, out = run(DS, "check", EX / "sheet-draft.csv", "--primary-domains", PRIM, "--max-age-days", "100000")
    expect("draft sheet is flagged", rc == 1, out)
    expect("S4 finds the blog-sourced measurement", "S4" in out and "some-blog.example.com" in out, out)
    expect("S3 finds the mixed benchmark versions", "S3  criterion Accuracy" in out, out)
    expect("S1 finds the measurement with no source", "S1  line 7" in out, out)
    expect("S2 finds the three rubric cells with no note", out.count("FLAG S2") == 3, out)
    rc, out = run(DS, "check", EX / "sheet.csv", "--primary-domains", PRIM, "--max-age-days", "100000")
    expect("corrected sheet passes, rubric share still reported", rc == 0 and "NOTE S2" in out, out)
    rc, out = run(DS, "check", EX / "sheet.csv", "--max-age-days", "100000")
    expect("without --primary-domains the example's own pages count as secondary", rc == 1 and "S4" in out, out)
    rc, out = run(DS, "check", EX / "sheet.csv", "--primary-domains", PRIM, "--max-age-days", "1")
    expect("S5 notes old access dates on a fast-moving subject", "S5" in out and rc == 0, out)
    rc, out = run(DS, "matrix", EX / "sheet.csv", "-o", t / "m.csv")
    head = (t / "m.csv").read_text().splitlines()
    expect("matrix writes one row per alternative in sheet order",
           rc == 0 and head[0] == "alternative,Accuracy,Throughput,Price,Context,Compliance"
           and head[1].startswith("Supplier A,85.2"), "\n".join(head))
    rc, out = run(DS, "table", EX / "sheet.csv", "-o", t / "tab.tex")
    tex = (t / "tab.tex").read_text()
    expect("table marks rubric cells and explains the mark",
           rc == 0 and tex.count(r"\textsuperscript{\dag}") == 4 and "score assigned by the authors" in tex, tex)
    bad = t / "bad.csv"
    bad.write_text("alternative,criterion,value,unit,kind,source,version,accessed,note\nA,X,1,,guess,,,,\n")
    rc, out = run(DS, "check", bad)
    expect("an unknown kind is refused", rc != 0 and "guess" in out, out)
    dv = t / "dv.csv"
    dv.write_text("alternative,criterion,value,unit,kind,source,version,accessed,note\n"
                  "A,X,1,,derived,,,2026-01-01,\nA,Y,2,,measured,10.1000/xyz,,2026-01-01,\n")
    rc, out = run(DS, "check", dv, "--max-age-days", "100000")
    expect("S6 flags a derived cell with no method; a DOI counts as primary", "S6" in out and "S4" not in out, out)

    # ------------------------------------------------------------ decision_audit.py
    rc, out = run(DA, "run", EX / "matrix.csv", "--cost", "Price", "--log", "Context", "--weights",
                  EX / "weights.csv", "--rubric", "Compliance", "--claim-top", "Supplier A", "--samples", "3000",
                  "--json", t / "a.json")
    rep = json.loads((t / "a.json").read_text())
    expect("example: A dominates B (D1)", ["Supplier A", "Supplier B"] in rep["dominance"], out)
    expect("example: baselines agree with the model (D2 note)", "NOTE D2" in out, out)
    expect("example: D3 flag, A first under >95% of weightings",
           rc == 1 and "FLAG D3" in out and rep["weight_space_top_share"]["Supplier A"] > 0.95, out)
    expect("example: D4 flip distance between 30% and 60%, towards C",
           0.3 < rep["flip_distance"] < 0.6 and "Supplier A -> Supplier C" in out, out)
    expect("example: D6 rubric weight is 20%", abs(rep["rubric_weight"] - 0.2) < 1e-9, out)
    expect("example: no D7 when the text recommends the computed winner", "D7" not in out, out)

    rc, out = run(DA, "run", EX / "matrix.csv", "--cost", "Price", "--log", "Context", "--weights",
                  EX / "weights.csv", "--claim-top", "Supplier C", "--samples", "500")
    expect("D7: recommending a non-winner is flagged", rc == 1 and "FLAG D7" in out and "Supplier C" in out, out)
    rc, out = run(DA, "run", EX / "matrix.csv", "--cost", "Price", "--log", "Context", "--weights",
                  EX / "weights.csv", "--claim-ranking", "Supplier A>Supplier C>Supplier B", "--samples", "500")
    expect("D7: a stated ranking that differs is flagged", "FLAG D7" in out, out)

    # trade-off matrix: no dominance, top pick flips easily, two criteria duplicate each other
    tm = t / "trade.csv"
    tm.write_text("alt,Q1,Q2,Cost\nP,90,80,10\nQ,80,70,6\nR,70,60,5\n")
    rc, out = run(DA, "run", tm, "--cost", "Cost", "--samples", "3000", "--json", t / "b.json")
    rep = json.loads((t / "b.json").read_text())
    expect("trade-off: no dominance and no D3 flag", rep["dominance"] == [] and "FLAG D3" not in out, out)
    expect("trade-off: Q1 and Q2 rank identically (D5 flag)", ["Q1", "Q2"] in rep["redundant_groups"], out)
    expect("trade-off: a small move flips the top pick", rep["flip_distance"] < 0.3, out)

    # plug-in scorer: reverse scorer makes the worst alternative the model's winner
    sc = t / "sc.py"
    sc.write_text("import numpy as np\ndef score(Z, w, is_cost):\n    Z = np.where(is_cost, -Z, Z)\n"
                  "    return -(Z - Z.min(0)).dot(w)\n")
    rc, out = run(DA, "run", tm, "--cost", "Cost", "--scorer", f"{sc}:score", "--samples", "200",
                  "--json", t / "c.json")
    rep = json.loads((t / "c.json").read_text())
    expect("--scorer is used for the model ranking", rep["scorer"] == "sc.py:score"
           and rep["model_ranking"][0] != "P", out)
    rc, out = run(DA, "run", tm, "--cost", "Nope")
    expect("an unknown criterion is refused", rc != 0 and "unknown criterion" in out, out)
    rc, out = run(DA, "run", tm, "--weights", "0.5,0.5")
    expect("a wrong number of weights is refused", rc != 0 and "2 weights for 3 criteria" in out, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
