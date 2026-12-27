#!/usr/bin/env python3
"""Self-test for goal.py and the Stop hook stop_gate.py. Run: python tests/research-os/test_goal.py (no pytest needed)."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
fails = 0


def run(cwd, *args, stdin=None, env=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, input=stdin,
                       env=env)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:800])


def hook(p, session="s1"):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(p)}
    rc, out = run(p, p / "tools/research-os/stop_gate.py",
                  stdin=json.dumps({"stop_hook_active": False, "session_id": session}), env=env)
    try:
        return rc, json.loads(out.strip().splitlines()[0]) if out.strip().startswith("{") else None, out
    except Exception:
        return rc, None, out


with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    rc, out = run(tmp, S / "rinit.py", "new", p, "--title", "t")
    T = p / "tools/research-os"
    G, R, L = T / "goal.py", T / "rlog.py", T / "ledger.py"
    expect("rinit copies goal.py and stop_gate.py", G.exists() and (T / "stop_gate.py").exists(), out)
    sj = json.loads((p / ".claude/settings.json").read_text())
    expect("settings.json registers the Stop hook", "stop_gate.py" in json.dumps(sj.get("hooks", {}).get("Stop")))
    expect("policy.toml has a [goal] section", "[goal]" in (p / "policy.toml").read_text())
    expect("AGENTS.md and GEMINI.md carry the stop rule for other agents",
           all("goal.py check-stop" in (p / f).read_text() for f in ("AGENTS.md", "GEMINI.md")))

    rc, out = run(p, G, "check-stop")
    expect("no goal: stopping allowed, with a reminder to record one", rc == 0 and "goal.py set" in out, out)
    rc, _, out = hook(p)
    expect("hook with no goal lets the agent stop", rc == 0 and "block" not in out, out)

    rc, out = run(p, G, "set", "--goal", "settle the conjecture", "--done-when", "file:results/x.md")
    expect("set needs --source", rc != 0 and "--source" in out, out)
    rc, out = run(p, G, "set", "--goal", "settle the conjecture", "--source", "user msg",
                  "--done-when", "judge:formalize the problem")
    expect("set warns on a criterion that is only an intermediate step, and on judge-only goals",
           rc == 0 and "step on the way" in out and "every criterion is a judgement" in out, out)
    rc, out = run(p, G, "set", "--goal", "narrower", "--source", "me", "--done-when", "file:a.txt")
    expect("the agent cannot replace an open goal", rc != 0 and "human" in out, out)
    rc, out = run(p, G, "set", "--goal", "prove or refute C1 and write it up", "--source", "user msg 2026-12-19",
                  "--by", "human:lg", "--done-when", "claim:C1 OR claim:C1=refuted OR claim:C1=retracted",
                  "--done-when", "file:paper/main.pdf", "--done-when", "cmd:test -f code/ok.flag",
                  "--done-when", "judge:the write-up answers the question in RESEARCH.md")
    expect("the human can replace the goal", rc == 0 and "G2" in out, out)
    rc, out = run(p, G, "status")
    expect("status shows four failing criteria", out.count("FAIL") == 4, out)

    rc, out = run(p, G, "check-stop")
    expect("check-stop refuses while criteria are unmet (exit 2)",
           rc == 2 and "do not stop" in out and "K1" in out and "not a reason to stop" in out
           and "safety-stop" in out and "another model" in out, out)
    rc, j, out = hook(p)
    expect("Stop hook blocks and gives the reason", rc == 0 and j and j.get("decision") == "block"
           and "K2" in j.get("reason", ""), out)

    rc, out = run(p, G, "pause", "--reason", "blocked", "--detail", "the bound does not close at all here",
                  "--tried", "two routes", "--unblock", "a new idea")
    expect("blocked pause refused without logged failed attempts", rc != 0 and "failed attempts" in out, out)
    rc, out = run(p, G, "pause", "--reason", "needs-human", "--detail", "short")
    expect("pause refuses a vague detail", rc != 0 and "six words" in out, out)
    rc, out = run(p, G, "pause", "--reason", "needs-human", "--detail",
                  "the definition of admissible is ambiguous for n even")
    expect("needs-human pause needs a question", rc != 0 and "--question" in out, out)

    run(p, R, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(p, R.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    run(p, R, "round", "open", "S01", "--goal", "g")
    for i in (1, 2):
        run(p, R, "attempt", "S01.R01", "--method", f"route {i}", "--result", "failed",
            "--why", "the estimate loses a log factor", "--lesson", "need a sharper input")
    rc, out = run(p, G, "pause", "--reason", "blocked", "--detail", "both routes lose a log factor at the same step",
                  "--tried", "Cauchy-Schwarz and a dyadic split", "--unblock", "a sharper large-sieve input")
    expect("blocked pause accepted after two failed attempts", rc == 0, out)
    rc, out = run(p, G, "check-stop")
    expect("a fresh pause allows stopping", rc == 0 and "Paused (blocked)" in out, out)
    rc, j, out = hook(p)
    expect("hook lets the agent stop on a fresh pause", rc == 0 and not j, out)
    run(p, R, "round", "close", "S01.R01", "--summary", "s", "--next", "try the large sieve")
    rc, out = run(p, G, "check-stop")
    expect("the pause lapses once new work is logged", rc == 2 and "try the large sieve" in out, out)

    rc, out = run(p, G, "meet", "K4", "--evidence", "it is fine")
    expect("meet refuses evidence that names no file or claim", rc != 0, out)
    rc, out = run(p, G, "meet", "K2", "--evidence", "RESEARCH.md")
    expect("meet refuses checkable criteria", rc != 0 and "checked from the files" in out, out)
    rc, out = run(p, G, "meet", "K4", "--evidence", "RESEARCH.md states the question; see section 2")
    expect("meet accepts evidence naming an existing file", rc == 0, out)

    rc, out = run(p, G, "done", "--summary", "all done")
    expect("done is refused while criteria fail", rc == 2 and "FAIL K1" in out, out)

    # runaway guard: repeated stops with no new work end in a recorded stall
    outs = [hook(p) for _ in range(4)]
    blocks = [o for o in outs if o[1] and o[1].get("decision") == "block"]
    expect("hook blocks max_idle_blocks (3) times without progress, then lets go", len(blocks) == 3 and not outs[3][1],
           "\n".join(o[2] for o in outs))
    rc, out = run(p, G, "status")
    expect("the stall is visible in status", "stopped 1 time" in out, out)

    # a stop by a platform safety check or a denied permission is always a valid reason to end
    rc, out = run(p, G, "pause", "--reason", "safety-stop", "--detail", "librarian batch 2 stopped",
                  "--request-id", "req_123")
    expect("safety-stop pause is accepted with a short detail and says not to retry or reroute",
           rc == 0 and "Do not retry" in out and "another model" in out and "req_123" in out, out)
    rc, j, out = hook(p)
    expect("hook lets the agent stop after a safety-stop pause", rc == 0 and not j, out)

    # per-session cap: even while work keeps being logged, the hook sends the agent back at most N times
    pol = p / "policy.toml"
    pol.write_text(pol.read_text().replace("max_blocks_per_session = 20", "max_blocks_per_session = 2"))
    run(p, R, "round", "open", "S01", "--goal", "g2")
    outs = []
    for i in range(3):
        run(p, R, "attempt", "S01.R02", "--method", f"route {i + 3}", "--result", "failed",
            "--why", "the same loss", "--lesson", "l")
        outs.append(hook(p, session="cap"))
    blocks = [o for o in outs if o[1] and o[1].get("decision") == "block"]
    expect("hook sends the agent back at most max_blocks_per_session times in one session",
           len(blocks) == 2 and not outs[2][1], "\n".join(o[2] for o in outs))
    rc, out = run(p, G, "status")
    expect("the session cap is visible in status", "limit of automatic continuations" in out, out)
    rc, j, out = hook(p, session="next")
    expect("a new session starts counting again", j and j.get("decision") == "block", out)
    pol.write_text(pol.read_text().replace("max_blocks_per_session = 2", "max_blocks_per_session = 20"))

    # meet every criterion
    run(p, L, "add", "C1", "--type", "computation", "--statement", "S", "--author", "A")
    rc, out = run(p, L, "demote", "C1", "--reason", "the statement was mistyped")
    expect("ledger demote works", rc == 0, out)
    (p / "paper").mkdir(exist_ok=True)
    (p / "paper/main.pdf").write_bytes(b"%PDF-1.5 x")
    (p / "code").mkdir(exist_ok=True)
    (p / "code/ok.flag").write_text("1")
    rc, out = run(p, G, "status")
    expect("claim OR alternative and file and cmd criteria now pass", out.count("PASS") == 4, out)
    rc, out = run(p, G, "check-stop")
    expect("check-stop allows stopping once every criterion passes", rc == 0 and "goal.py done" in out, out)
    rc, out = run(p, G, "done", "--summary", "C1 refuted, write-up in paper/main.pdf")
    expect("done succeeds", rc == 0, out)
    rc, out = run(p, G, "check")
    expect("check is clean", rc == 0 and "done" in out, out)
    rc, j, out = hook(p)
    expect("hook lets the agent stop once the goal is done", rc == 0 and not j, out)
    rc, out = run(p, T / "rlog.py", "check")
    expect("the shared log's hash chain is intact", rc == 0, out)

    # step back: after max_rounds_without_progress closed rounds with no step closed, no new round and no
    # more pushing; a plain report and the human's decision first
    q = Path(tmp) / "sb"
    run(tmp, S / "rinit.py", "new", q, "--title", "t")
    pq = q / "policy.toml"
    pq.write_text(pq.read_text().replace("max_rounds_without_progress = 8", "max_rounds_without_progress = 3")
                  .replace("max_probes_per_step = 4", "max_probes_per_step = 0"))
    Gq, Rq = q / "tools/research-os/goal.py", q / "tools/research-os/rlog.py"
    run(q, Gq, "set", "--goal", "close every row", "--source", "user msg", "--done-when", "file:results/all.md")
    run(q, Rq, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(q, Rq.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    for i in range(3):
        rc, out = run(q, Rq, "round", "open", "S01", "--goal", f"variant {i}")
        rid = out.splitlines()[0].strip()
        run(q, Rq, "attempt", rid, "--method", f"variant {i}", "--result", "failed", "--why", "w", "--lesson", "l")
        run(q, Rq, "round", "close", rid, "--summary", "s", "--next", "n")
    rc, out = run(q, Rq, "round", "open", "S01", "--goal", "variant 4")
    expect("after max_rounds_without_progress rounds with no step closed, no new round",
           rc != 0 and "Step back" in out and "step-back" in out, out)
    rc, j, out = hook(q)
    expect("the Stop hook asks for the status report, not for another variant",
           j and j.get("decision") == "block" and "plain words" in j.get("reason", ""), out)
    rc, out = run(q, Gq, "pause", "--reason", "step-back", "--detail", "three variants failed the same way",
                  "--report", "plan/status.md")
    expect("step-back needs a written report", rc != 0 and "report" in out, out)
    (q / "plan/status.md").write_text(("Proved: rows 1-71. Missing: rows 72-79. " * 16) + "\n")
    rc, out = run(q, Gq, "pause", "--reason", "step-back", "--detail", "three variants failed the same way",
                  "--report", "plan/status.md")
    expect("step-back pause recorded with the report", rc == 0 and "human" in out, out)
    rc, j, out = hook(q)
    expect("the hook lets the session end after the step back", rc == 0 and not j, out)
    rc, out = run(q, Rq, "round", "open", "S01", "--goal", "variant 4")
    expect("still no new round until the human decides", rc != 0, out)
    rc, out = run(q, Gq, "resume", "--by", "agent", "--decision", "go on with rows 72-79")
    expect("only the human can resume", rc != 0, out)
    rc, out = run(q, Gq, "resume", "--by", "human:lg", "--decision", "change course to the hyperplane route")
    rc2, out2 = run(q, Rq, "round", "open", "S01", "--goal", "hyperplane route")
    expect("after the human's decision rounds open again", rc == 0 and rc2 == 0, out + out2)

    # guard hook lets goal.py through
    rc, out = run(p, T / "guard_writes.py",
                  stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": "python goal.py set > log/events.jsonl"}}))
    expect("guard_writes lets goal.py commands through", rc == 0, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
