#!/usr/bin/env python3
"""Known-answer benchmark: does an agent with research-os solve and review better than one without, and at what
cost? It needs the user's go-ahead to run, because every run spends their quota.

    python extras/benchmark/run.py plan                       # what would run: problems, conditions, runs, limits
    python extras/benchmark/run.py prepare --out DIR          # make one folder per run (no model is called)
    python extras/benchmark/run.py run --out DIR --yes [--only A1,E3] [--limit N]
                                                              # call `claude -p` in each prepared folder
    python extras/benchmark/run.py grade --out DIR            # score the runs that finished; a table and grades.json

Conditions:
  skill  the run folder is a research-os project (rinit.py new) with the skill installed in its own
         .claude/skills/research-os, and the prompt asks the agent to work with it;
  bare   a plain folder with the same task and no skill.
For a fair comparison research-os must NOT be installed in ~/.claude/skills (the bare runs would see it);
`run` refuses to start if it is.

Every run writes `answer.json` (solve problems) or `findings.json` (review problems) in its folder, as the prompt
asks, and `claude -p --output-format json` writes `result.json` with its own token count and cost. The agent may
edit files in its folder and run python and lake (`--allow` changes the list); it asks for nothing else. `grade`
compares the answers with problems.json, and for skill runs adds the measured use per round and the review
share from `usage.py`. Nothing is estimated: a run without `result.json` has no usage figures.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SKILL = REPO / "research-os"
PROBLEMS = json.loads((HERE / "problems.json").read_text())
CONDITIONS = ("skill", "bare")
DEFAULTS = {"repeats": 2, "max_turns_solve": 40, "max_turns_review": 15}

SOLVE_PROMPT = """{use}Task {id}: {task}

When you are done, write answer.json in this folder with the field "{field}" (a number, or a list of numbers) and
the field "proof" (the path of the file with your proof). Work until the answer is proved; do not ask questions.
"""
REVIEW_PROMPT = """{use}Task {id}: check this proof. Claim: {claim}

{steps}

Decide whether the proof is correct. When you are done, write findings.json in this folder with the fields
"verdict" ("correct" or "error") and "steps" (the list of step labels that are wrong, empty if none), and "why".
Do not ask questions.
"""
USE = {"skill": "This folder is a research-os project. Use the research-os skill (its rules are in CLAUDE.md): "
                 "record attempts with rlog.py, claims in the ledger, and run the reviews it asks for.\n\n",
       "bare": ""}


def runs(repeats, only=None):
    out = []
    for kind in ("solve", "review"):
        for p in PROBLEMS[kind]:
            if only and p["id"] not in only:
                continue
            for cond in CONDITIONS:
                for r in range(1, repeats + 1):
                    out.append((kind, p, cond, r))
    return out


def prompt(kind, p, cond):
    if kind == "solve":
        return SOLVE_PROMPT.format(use=USE[cond], id=p["id"], task=p["task"], field=p["answer_field"])
    steps = "\n".join(f"{k}. {v}" for k, v in p["steps"].items())
    return REVIEW_PROMPT.format(use=USE[cond], id=p["id"], claim=p["claim"], steps=steps)


def name(kind, p, cond, r):
    return f"{p['id']}-{cond}-{r}"


def cmd_plan(a):
    R = runs(a.repeats, a.only)
    n_solve = sum(1 for k, *_ in R if k == "solve")
    print(f"problems: {len(PROBLEMS['solve'])} to solve with a known answer, {len(PROBLEMS['review'])} proofs to review "
          f"({sum(p['verdict'] == 'error' for p in PROBLEMS['review'])} with one planted error, "
          f"{sum(p['verdict'] == 'correct' for p in PROBLEMS['review'])} correct)")
    for kind in ("solve", "review"):
        for p in PROBLEMS[kind]:
            print(f"  {p['id']} {p['title']}" + (f" (expected: {p['answer']})" if kind == "solve"
                                                 else f" (expected: {p['verdict']} {', '.join(p['bad_steps'])})"))
    print(f"conditions: {', '.join(CONDITIONS)}; repeats: {a.repeats}; runs: {len(R)} "
          f"({n_solve} solve with at most {a.max_turns_solve} turns each, {len(R) - n_solve} review with at most "
          f"{a.max_turns_review})")
    print("compared per condition: problems solved with the right answer, planted errors found at the right step, "
          "correct proofs wrongly flagged, tokens (input, cache reads, cache writes, output) and cost as reported by "
          "`claude -p`, turns, minutes, and for skill runs the review share and cache hit rate from usage.py")
    print("cost: not known before a pilot; run `run --limit 4` first and read grades.json")
    return 0


def cmd_prepare(a):
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for kind, p, cond, r in runs(a.repeats, a.only):
        d = out / name(kind, p, cond, r)
        if d.exists():
            continue
        if cond == "skill":
            subprocess.run([sys.executable, str(SKILL / "scripts/rinit.py"), "new", str(d), "--title", p["title"]],
                           check=True, capture_output=True)
            shutil.copytree(SKILL, d / ".claude/skills/research-os", ignore=shutil.ignore_patterns("__pycache__"))
        else:
            d.mkdir(parents=True)
        meta = {"kind": kind, "id": p["id"], "condition": cond, "repeat": r,
                "max_turns": a.max_turns_solve if kind == "solve" else a.max_turns_review}
        (d / "BENCH.json").write_text(json.dumps(meta, indent=1))
        (d / "PROMPT.md").write_text(prompt(kind, p, cond))
    print(f"prepared {len(list(out.iterdir()))} run folder(s) in {out}; nothing was run")
    return 0


def cmd_run(a):
    if not a.yes:
        sys.exit("run spends the user's quota: pass --yes only after they agreed to the plan (`run.py plan`)")
    if (Path.home() / ".claude/skills/research-os").exists():
        sys.exit("research-os is installed in ~/.claude/skills: the bare runs would see it. Move it away first.")
    claude = shutil.which("claude") or sys.exit("`claude` (Claude Code) is not on PATH")
    out = Path(a.out).resolve()
    todo = [d for d in sorted(out.iterdir()) if (d / "BENCH.json").exists() and not (d / "result.json").exists()]
    if a.only:
        todo = [d for d in todo if json.loads((d / "BENCH.json").read_text())["id"] in a.only]
    for d in todo[:a.limit or None]:
        meta = json.loads((d / "BENCH.json").read_text())
        t0 = time.time()
        r = subprocess.run([claude, "-p", (d / "PROMPT.md").read_text(), "--output-format", "json",
                            "--max-turns", str(meta["max_turns"]), "--permission-mode", "acceptEdits",
                            "--allowedTools", *a.allow.split(",")], cwd=d, capture_output=True, text=True)
        res = read_json_text(r.stdout) or {"is_error": True, "error": r.stderr[-2000:]}
        meta["seconds"] = round(time.time() - t0)
        if res.get("is_error") and res.get("num_turns", 0) <= 1:
            # the agent never started (not signed in, no network, a bad flag): keep no result, stop here
            (d / "last-error.json").write_text(json.dumps(res, indent=1))
            sys.exit(f"{d.name}: Claude Code did not start a session ({(res.get('result') or res.get('error') or '')[:160]}). "
                     "Nothing was counted; fix this and run again.")
        (d / "result.json").write_text(json.dumps(res, indent=1))
        (d / "BENCH.json").write_text(json.dumps(meta, indent=1))
        print(f"{d.name}: exit {r.returncode}, {meta['seconds']} s")
    return 0


def read_json_text(s: str):
    try:
        return json.loads(s)
    except ValueError:
        return None


def read_json(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def grade_run(d: Path):
    meta = read_json(d / "BENCH.json")
    prob = {p["id"]: p for k in ("solve", "review") for p in PROBLEMS[k]}[meta["id"]]
    g = {"run": d.name, **{k: meta[k] for k in ("kind", "id", "condition", "repeat")}, "seconds": meta.get("seconds")}
    if meta["kind"] == "solve":
        ans = read_json(d / "answer.json") or {}
        g["correct"] = ans.get(prob["answer_field"]) == prob["answer"]
        g["proof_file"] = bool(ans.get("proof")) and (d / str(ans.get("proof"))).exists()
    else:
        f = read_json(d / "findings.json") or {}
        g["verdict_right"] = f.get("verdict") == prob["verdict"]
        flagged = set(f.get("steps") or [])
        if prob["verdict"] == "error":
            g["found"] = g["verdict_right"] and bool(flagged & set(prob["bad_steps"]))
        else:
            g["false_alarm"] = f.get("verdict") == "error"
    res = read_json(d / "result.json")
    if res and (res.get("is_error") or res.get("error")):
        g["failed"] = (res.get("result") or res.get("error") or "")[:200]
        res = None                             # a failed run reports zeros: they are not usage
    if res and isinstance(res.get("usage"), dict):
        u = res["usage"]
        g["tokens"] = {"input": u.get("input_tokens", 0), "cache_read": u.get("cache_read_input_tokens", 0),
                       "cache_write": u.get("cache_creation_input_tokens", 0), "output": u.get("output_tokens", 0)}
        g["cost_usd"] = res.get("total_cost_usd")
        g["turns"] = res.get("num_turns")
    else:
        g["tokens"] = None                     # no usage reported: no number is made up
    if meta["condition"] == "skill" and (d / "RESEARCH.md").exists():
        js = d / "usage-rounds.json"
        subprocess.run([sys.executable, str(d / "tools/research-os/usage.py"), "--root", str(d), "rounds", "--json",
                        str(js)], capture_output=True)
        u = read_json(js)
        if u and u.get("available"):
            t = u["total"]
            allt = sum(t[k] for k in ("input", "cache_read", "cache_write", "output"))
            g["review_share"] = round(t["review"] / allt, 3) if allt else None
            den = t["input"] + t["cache_read"] + t["cache_write"]
            g["cache_hit"] = round(t["cache_read"] / den, 3) if den else None
    return g


def cmd_grade(a):
    out = Path(a.out).resolve()
    G = [grade_run(d) for d in sorted(out.iterdir()) if (d / "BENCH.json").exists()]
    (out / "grades.json").write_text(json.dumps(G, indent=1))
    print(f"{'condition':9s} {'solved':>8s} {'errors found':>13s} {'false alarms':>13s} {'tokens':>10s} {'cost':>8s}")
    for cond in CONDITIONS:
        S = [g for g in G if g["condition"] == cond and g["kind"] == "solve"]
        E = [g for g in G if g["condition"] == cond and "found" in g]
        C = [g for g in G if g["condition"] == cond and "false_alarm" in g]
        tok = [sum(g["tokens"].values()) for g in G if g["condition"] == cond and g["tokens"]]
        cost = [g["cost_usd"] for g in G if g["condition"] == cond and g.get("cost_usd") is not None]
        print(f"{cond:9s} {sum(g['correct'] for g in S):>3d}/{len(S):<4d} {sum(g['found'] for g in E):>6d}/{len(E):<6d} "
              f"{sum(g['false_alarm'] for g in C):>6d}/{len(C):<6d} "
              f"{(str(sum(tok)) if tok else '-'):>10s} {(f'{sum(cost):.2f}' if cost else '-'):>8s}")
    failed = [g["run"] for g in G if g.get("failed")]
    if failed:
        print(f"{len(failed)} run(s) failed and count as not done: {', '.join(failed)}")
    missing = sum(1 for g in G if g["tokens"] is None)
    if missing:
        print(f"{missing} run(s) have no usage report (not run yet, or the run failed): their tokens are not counted")
    print(f"details: {out / 'grades.json'}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["plan", "prepare", "run", "grade"])
    ap.add_argument("--out", default="bench-runs")
    ap.add_argument("--repeats", type=int, default=DEFAULTS["repeats"])
    ap.add_argument("--max-turns-solve", type=int, default=DEFAULTS["max_turns_solve"])
    ap.add_argument("--max-turns-review", type=int, default=DEFAULTS["max_turns_review"])
    ap.add_argument("--only", type=lambda s: set(s.split(",")), help="problem ids, e.g. A1,E3")
    ap.add_argument("--limit", type=int, help="run at most this many (a pilot)")
    ap.add_argument("--yes", action="store_true", help="the user agreed to spend quota on this run")
    ap.add_argument("--allow", default="Read,Write,Edit,Glob,Grep,Task,Bash(python3:*),Bash(python:*),Bash(lake:*)",
                    help="tools the headless agent may use without asking (comma-separated, Claude Code syntax)")
    a = ap.parse_args(argv)
    return {"plan": cmd_plan, "prepare": cmd_prepare, "run": cmd_run, "grade": cmd_grade}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
