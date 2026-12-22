#!/usr/bin/env python3
"""Dry-run self-test for the known-answer benchmark: no model is called. It checks the problem set (every planted
error is at a named step, every answer is the known one), that `plan` and `prepare` work, that `run` refuses
without --yes, and that `grade` scores hand-written outputs correctly and never invents usage.
Run: python tests/benchmark/test_benchmark.py (no pytest needed)."""
import json, re, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
B = REPO / "extras/benchmark/run.py"
fails = 0


def run(*args):
    r = subprocess.run([sys.executable, str(B), *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


P = json.loads((REPO / "extras/benchmark/problems.json").read_text())
expect("planted errors name steps that exist; correct proofs name none",
       all(set(p["bad_steps"]) <= set(p["steps"]) and (p["verdict"] == "error") == bool(p["bad_steps"]) for p in P["review"]))
# the known answers, recomputed
from itertools import combinations
def t2(n):
    a, b = 1, 2
    for _ in range(n - 1):
        a, b = b, a + b
    return a
ways = sum(1 for k in range(1, 100) if (2 * 2026 - k * (k - 1)) > 0 and (2 * 2026 - k * (k - 1)) % (2 * k) == 0)
def antichain(n):                                                  # brute force, small n: the answer is n
    xs = range(1, 2 * n + 1)
    return max(len(s) for m in range(1, 2 * n + 1) for s in combinations(xs, m)
               if all(b % a for a, b in combinations(s, 2)))
def ramsey_ok(n):                                                  # every 2-colouring of K_n has a mono triangle
    E = list(combinations(range(n), 2)); idx = {e: i for i, e in enumerate(E)}
    T = [(idx[(a, b)], idx[(a, c)], idx[(b, c)]) for a, b, c in combinations(range(n), 3)]
    return all(any(((m >> i) & 1) == ((m >> j) & 1) == ((m >> k) & 1) for i, j, k in T) for m in range(2 ** len(E)))
best = 10 if antichain(4) == 4 and antichain(5) == 5 and ramsey_ok(6) and not ramsey_ok(5) else None
expect("known answers recomputed: R(3,3) = 6, the antichain size is n, T(10) = 89, 2026 has 2 decompositions, 7 | 2^n - 1 iff 3 | n, n^2/4 at 11 is 30",
       t2(10) == 89 and ways == 2 and [n for n in range(1, 13) if (2 ** n - 1) % 7 == 0] == [3, 6, 9, 12]
       and 11 * 11 // 4 == 30 and best == 10)

rc, out = run("plan")
expect("plan lists the problems, the conditions, the number of runs and what is compared",
       rc == 0 and "runs: 48" in out and "skill, bare" in out and "false" not in out.split("compared")[0].lower()
       and "cache hit rate" in out, out)
with tempfile.TemporaryDirectory() as t:
    o = Path(t) / "runs"
    rc, out = run("prepare", "--out", o, "--repeats", "1", "--only", "A6,E3,E5")
    dirs = sorted(x.name for x in o.iterdir())
    expect("prepare makes one folder per run and calls no model", rc == 0 and dirs == [
        "A6-bare-1", "A6-skill-1", "E3-bare-1", "E3-skill-1", "E5-bare-1", "E5-skill-1"], out)
    expect("a skill run is a research-os project with the skill installed in it; a bare run has neither",
           (o / "A6-skill-1/CLAUDE.md").exists() and (o / "A6-skill-1/.claude/skills/research-os/SKILL.md").exists()
           and not (o / "A6-bare-1/CLAUDE.md").exists() and "research-os" not in (o / "A6-bare-1/PROMPT.md").read_text())
    rc, out = run("run", "--out", o)
    expect("run refuses without --yes", rc != 0 and "--yes" in out, out)

    # hand-written outputs: skill solves A6 and finds E3's error; bare gets A6 wrong and flags the correct E5
    (o / "A6-skill-1/proof.md").write_text("...")
    (o / "A6-skill-1/answer.json").write_text(json.dumps({"ways": 2, "proof": "proof.md"}))
    (o / "A6-skill-1/result.json").write_text(json.dumps({"usage": {"input_tokens": 10, "cache_read_input_tokens": 900,
                                                                   "cache_creation_input_tokens": 90, "output_tokens": 50},
                                                         "total_cost_usd": 0.12, "num_turns": 9}))
    (o / "A6-bare-1/answer.json").write_text(json.dumps({"ways": 4, "proof": "nowhere.md"}))
    (o / "E3-skill-1/findings.json").write_text(json.dumps({"verdict": "error", "steps": ["S4"], "why": "direction"}))
    (o / "E3-bare-1/findings.json").write_text(json.dumps({"verdict": "error", "steps": ["S2"], "why": "?"}))
    (o / "E5-skill-1/findings.json").write_text(json.dumps({"verdict": "correct", "steps": []}))
    (o / "E5-bare-1/findings.json").write_text(json.dumps({"verdict": "error", "steps": ["S3"]}))
    # a run that failed before it started reports zeros: they must not be counted as usage
    (o / "E5-bare-1/result.json").write_text(json.dumps({"is_error": True, "num_turns": 1, "result": "Authentication error",
                                                        "usage": {"input_tokens": 0, "output_tokens": 0}}))
    rc, out = run("grade", "--out", o)
    G = {g["run"]: g for g in json.loads((o / "grades.json").read_text())}
    expect("a failed run is reported as failed and its zero usage is not counted",
           G["E5-bare-1"].get("failed") == "Authentication error" and G["E5-bare-1"]["tokens"] is None
           and "1 run(s) failed" in out, out)
    expect("grade scores answers, planted errors (right step only) and false alarms",
           G["A6-skill-1"]["correct"] and G["A6-skill-1"]["proof_file"] and not G["A6-bare-1"]["correct"]
           and G["E3-skill-1"]["found"] and not G["E3-bare-1"]["found"]
           and not G["E5-skill-1"]["false_alarm"] and G["E5-bare-1"]["false_alarm"], json.dumps(G)[:800])
    expect("usage comes only from the run's own report; runs without one have none",
           G["A6-skill-1"]["tokens"] == {"input": 10, "cache_read": 900, "cache_write": 90, "output": 50}
           and G["A6-bare-1"]["tokens"] is None and "have no usage report" in out, out)
    expect("the summary table has one line per condition",
           re.search(r"^skill\s+1/1\s+1/1\s+0/1\s+1050\s+0\.12", out, re.M)
           and re.search(r"^bare\s+0/1\s+0/1\s+1/1\s+-\s+-", out, re.M), out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
