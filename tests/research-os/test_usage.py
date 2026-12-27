#!/usr/bin/env python3
"""Self-test for usage.py on session records written here in Claude Code's JSONL format: messages split over several
lines are counted once, each message goes to the round open at its time, review subagents are found by their
own agent type or by the Task call that started them, no number is printed when there are no records, and no message
text from the records reaches the output or the project.
Run: python tests/research-os/test_usage.py (no pytest needed)."""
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
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def asst(t, mid, u, cwd, side=False, content=None, agent=None):
    e = {"type": "assistant", "timestamp": t, "cwd": cwd, "isSidechain": side,
         "message": {"id": mid, "role": "assistant", "usage": u, "content": content or [{"type": "text", "text": "x"}]}}
    if agent:
        e["agentType"] = agent
    return json.dumps(e)


def U(i, r, w, o):
    return {"input_tokens": i, "cache_read_input_tokens": r, "cache_creation_input_tokens": w, "output_tokens": o}


with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    run(tmp, S / "rinit.py", "new", p, "--title", "t")
    T = p / "tools/research-os"
    US, R = T / "usage.py", T / "rlog.py"
    expect("rinit copies usage.py and env_check.py", US.exists() and (T / "env_check.py").exists())
    rc, out = run(p, US, "--transcripts", Path(tmp) / "none", "rounds")
    expect("no session records: says so, prints no number, exit 1", rc == 1 and "no usage recorded" in out
           and "no estimate" in out, out)

    run(p, R, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(p, R.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    run(p, R, "round", "open", "S01", "--goal", "first")
    run(p, R, "attempt", "S01.R01", "--method", "m", "--result", "failed", "--why", "w", "--lesson", "l")
    rc, out = run(p, R, "round", "close", "S01.R01", "--summary", "s", "--next", "n")
    expect("round closed", rc == 0, out)
    ev = [json.loads(l) for l in (p / "log/events.jsonl").read_text().splitlines()]
    o1 = next(e["ts"] for e in ev if e["kind"] == "round_open")
    c1 = next(e["ts"] for e in ev if e["kind"] == "round_close")
    # times relative to the round: inside it means equal to its open time (the round lasted under a second)
    cwd = str(p)
    SECRET = "PLANTED-TEXT-7f3a9c"
    td = Path(tmp) / "sessions"
    (td / "sess/subagents").mkdir(parents=True)
    main = [
        asst("2000-01-01T00:00:00Z", "m0", U(100, 0, 900, 50), cwd),                        # before any round
        asst(o1, "m1", U(10, 800, 100, 40), cwd),                                           # in S01.R01
        asst(o1, "m1", U(10, 800, 100, 40), cwd),                                           # same message, second block
        asst(o1, "m2", U(5, 900, 0, 20), cwd, content=[{"type": "tool_use", "id": "tu1", "name": "Task",
                                                         "input": {"subagent_type": "blue-team"}}]),
        json.dumps({"type": "user", "timestamp": c1, "cwd": cwd, "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "tu1", "content": "report"}]}}),
        asst(o1, "m3", U(1, 1, 1, 1), "/somewhere/else"),                                  # another project
        asst(o1, "m4", U(0, 0, 0, 0), cwd, content=[{"type": "thinking", "thinking": SECRET},
                                                     {"type": "text", "text": SECRET}]),
    ]
    (td / "sess.jsonl").write_text("\n".join(main) + "\n")
    sub = [asst(o1, "s1", U(50, 0, 2000, 300), cwd, side=True),                             # window -> blue-team
           asst(o1, "s2", U(10, 100, 0, 10), cwd, side=True, agent="reader")]               # own agent type
    (td / "sess/subagents/agent-1.jsonl").write_text("\n".join(sub) + "\n")
    js = Path(tmp) / "u.json"
    rc, out = run(p, US, "--sessions", td, "rounds", "--json", js)
    d = json.loads(js.read_text()) if js.exists() else {}
    rows = {r["round"]: r for r in d.get("rounds", [])}
    r1 = rows.get("S01.R01", {})
    expect("prints a table with a total", rc == 0 and "S01.R01" in out and "total" in out, out)
    expect("a message split over two lines is counted once; another project's message is left out",
           r1.get("messages") == 5 and r1.get("input") == 10 + 5 + 50 + 10, json.dumps(r1))
    expect("usage before the first round is kept apart", rows.get("(before any round)", {}).get("cache_write") == 900,
           json.dumps(rows))
    review = 50 + 2000 + 300
    allt = sum(r1.get(k, 0) for k in ("input", "cache_read", "cache_write", "output"))
    expect("the subagent started by a blue-team Task call counts as review; the reader does not",
           r1.get("review") == review and r1.get("review_agents") == {"blue-team": review}, json.dumps(r1))
    expect("cache hit rate and review share are printed for the round",
           f"{100 * (800 + 900 + 100) / (10 + 800 + 100 + 5 + 900 + 50 + 2000 + 10 + 100):4.0f}%" in out
           and f"{100 * review / allt:6.0f}%" in out, out)
    rc, out = run(p, US, "--sessions", td, "sources")
    expect("sources lists the files read", "sess.jsonl" in out and "agent-1.jsonl" in out, out)
    leaked = [str(f) for f in p.rglob("*") if f.is_file() and SECRET in f.read_text(errors="replace")]
    expect("no message text from the records is printed or written into the project",
           SECRET not in out and SECRET not in js.read_text() and not leaked, leaked)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
