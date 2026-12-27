#!/usr/bin/env python3
"""Self-test for keeping reviews small: one re-review per statement, disputes and how they are settled, the review
budget (count and token share), its hook and the review-budget pause. Run: python tests/research-os/test_lean_review.py
(no pytest needed)."""
import json, os, re, subprocess, sys, tempfile, time
from datetime import datetime, timedelta, timezone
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
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    home = tmp / "home"
    home.mkdir()
    env = {**os.environ, "HOME": str(home)}
    env.pop("CLAUDE_PROJECT_DIR", None)
    p = tmp / "proj"
    run(tmp, S / "rinit.py", "new", p, "--title", "t")
    T = p / "tools/research-os"
    L, G, RV, ST, R = T / "ledger.py", T / "goal.py", T / "reviews.py", T / "state.py", T / "rlog.py"
    pol = p / "policy.toml"
    text = pol.read_text()

    # ---- the template
    expect("policy: one re-review, a review count and a token share", "max_fix_rounds = 1" in text
           and "max_reviews_between_progress = 4" in text and "max_review_share = 0.3" in text, text)
    sj = json.loads((p / ".claude/settings.json").read_text())
    pre = sj["hooks"]["PreToolUse"]
    expect("settings: a Task|Agent hook runs reviews.py", any(g.get("matcher") == "Task|Agent" and "reviews.py" in
                                                              json.dumps(g) for g in pre), json.dumps(pre))
    expect("reviews.py is installed in the project", (T / "reviews.py").exists())
    for f in ("CLAUDE.md", ".claude/agents/blue-team.md"):
        body = (p / f).read_text()
        expect(f"{f} says minor issues are listed, not fixed", "Deferred" in body or "do not fix them now" in body, body[-600:])

    def ev(cid, kind, by, art, oc=None, om=None):
        a = [L, "evidence", cid, "--kind", kind, "--by", by, "--artifact", art]
        if oc is not None:
            a += ["--open-critical", str(oc), "--open-major", str(om)]
        return run(p, *a, env=env)

    def base(cid, stmt):
        d = p / "evidence" / cid
        d.mkdir(parents=True, exist_ok=True)
        (d / "check.py").write_text("assert 2 + 2 == 4\n")
        (d / "review.md").write_text("independent review\n")
        run(p, L, "add", cid, "--type", "lemma", "--author", "author-a", "--statement", stmt, env=env)
        run(p, L, "evidence", cid, "--kind", "self-check", "--by", "author-a", env=env)
        ev(cid, "exact-check", "author-a", f"evidence/{cid}/check.py")
        ev(cid, "independent-review", "rev-b", f"evidence/{cid}/review.md")

    # make the count limit high for now, to test the fix loop on its own
    pol.write_text(text.replace("max_reviews_between_progress = 4", "max_reviews_between_progress = 0"))

    # ---- one review, one re-review, then no third report on the same statement
    base("C1", "Every 3x3 tensor of rank 5 has a flattening of rank 3")
    bt = p / "blueteam"
    for i in (1, 2, 3):
        (bt / f"BT00{i}-C1.md").write_text(f"# BT00{i}\nI{i}: major: step 2 fails for n odd\n")
    rc, out = ev("C1", "blue-team", "bt-1", "blueteam/BT001-C1.md", 0, 1)
    rc, out = ev("C1", "blue-team", "bt-2", "blueteam/BT002-C1.md", 0, 1)
    expect("the re-review is recorded", rc == 0, out)
    rc, out = ev("C1", "blue-team", "bt-3", "blueteam/BT003-C1.md", 0, 0)
    expect("a third blue-team report on the same statement is refused", rc != 0 and "no further fix round" in out, out)
    expect("the refusal names dispute and the human's review-again", "ledger.py dispute" in out
           and "review-again" in out, out)
    rc, out = run(p, ST, "render", env=env)
    card = (p / "STATE.md").read_text()
    expect("the state card says to stop the fix loop", "C1: 2 blue-team reports" in card and "stop the fix loop" in card, card)

    # ---- a dispute: recorded once, settled by a check or by the human
    rc, out = run(p, L, "dispute", "C1", "--report", "blueteam/BT001-C1.md", "--issue", "I1", "--severity", "major",
                  "--author-says", "n odd is covered by Lemma C0 applied twice", "--reviewer-says",
                  "Lemma C0 needs n at least 5 here", env=env)
    expect("a dispute on a recorded report is accepted",
           rc == 0, out)
    rc, out = run(p, L, "dispute", "C1", "--report", "blueteam/BT003-C1.md", "--issue", "I3", "--severity", "major",
                  "--author-says", "it holds by the same argument as before", "--reviewer-says", "no it does not hold",
                  env=env)
    expect("a dispute on a report that was not recorded is refused", rc != 0 and "not a blue-team report" in out, out)
    rc, out = run(p, L, "dispute", "C1", "--report", "blueteam/BT002-C1.md", "--issue", "I2", "--severity", "major",
                  "--author-says", "fine", "--reviewer-says", "not fine", env=env)
    expect("positions of a word or two are refused", rc != 0 and "in a sentence" in out, out)
    (p / "evidence/C1/n7.py").write_text("assert sum(range(7)) == 21\n")
    rc, out = run(p, L, "dispute", "C1", "--report", "blueteam/BT002-C1.md", "--issue", "I2", "--severity", "major",
                  "--author-says", "the bound holds for n = 7 as computed in step 2",
                  "--reviewer-says", "step 2 divides by n - 7, so n = 7 is not covered",
                  "--check", "evidence/C1/n7.py: compute the case n = 7 directly", env=env)
    expect("a dispute with a check is recorded", rc == 0 and "Run the check" in out, out)
    rc, out = run(p, L, "dispute", "C1", "--report", "blueteam/BT002-C1.md", "--issue", "I2", "--severity", "major",
                  "--author-says", "the bound holds for n = 7 as computed", "--reviewer-says", "it is still not covered",
                  env=env)
    expect("the same issue cannot be disputed twice", rc != 0 and "already disputed" in out, out)
    run(p, ST, "render", env=env)
    card = (p / "STATE.md").read_text()
    expect("open disputes are listed on the state card", "disputed: C1 I2" in card and "settle it by" in card, card)
    rc, out = run(p, L, "promote", "C1", env=env)
    expect("a disputed claim is not promoted", rc == 2 and "open issues" in out, out)
    rc, out = run(p, L, "settle", "C1", "--issue", "I1", "--decision", "author", "--by", "check:evidence/C1/n7.py",
                  "--why", "computed", env=env)
    expect("a dispute recorded without a check is settled by the human, not by a script", rc != 0 and "human" in out, out)
    rc, out = run(p, L, "settle", "C1", "--issue", "I2", "--decision", "author", "--by", "agent-a", "--why", "x", env=env)
    expect("settle needs human:<name> or check:<file>", rc != 0 and "human:" in out, out)
    rc, out = run(p, L, "settle", "C1", "--issue", "I2", "--decision", "author", "--by", "check:evidence/C1/n7.py",
                  "--why", "the case n = 7 holds", env=env)
    expect("the check settles its dispute", rc == 0, out)
    rc, out = run(p, L, "promote", "C1", env=env)
    expect("with the only open issue of the latest report settled for the author, the claim is promoted",
           rc == 0 and "PROMOTED" in out and "settled for the author" in out, out)

    # ---- settled for the reviewer: one more round to check the fix; review-again by the human
    base("C2", "The flattening map is injective on the open set U")
    for i in (4, 5, 6, 7):
        (bt / f"BT00{i}-C2.md").write_text(f"# BT00{i}\n")
    ev("C2", "blue-team", "bt-4", "blueteam/BT004-C2.md", 1, 0)
    ev("C2", "blue-team", "bt-5", "blueteam/BT005-C2.md", 1, 0)
    run(p, L, "dispute", "C2", "--report", "blueteam/BT005-C2.md", "--issue", "I1", "--severity", "critical",
        "--author-says", "injectivity follows from the rank computation", "--reviewer-says",
        "the rank computation is only generic, not on all of U", env=env)
    rc, out = run(p, L, "settle", "C2", "--issue", "I1", "--decision", "reviewer", "--by", "human:pat",
                  "--why", "the reviewer is right; fix the proof", env=env)
    expect("the human settles for the reviewer", rc == 0, out)
    rc, out = ev("C2", "blue-team", "bt-6", "blueteam/BT006-C2.md", 0, 0)
    expect("a ruling for the reviewer allows one re-review of the fix", rc == 0, out)
    rc, out = ev("C2", "blue-team", "bt-7", "blueteam/BT007-C2.md", 0, 0)
    expect("and only one: a clean report that still counts is not repeated", rc != 0 and "left nothing open" in out, out)
    rc, out = run(p, L, "settle", "C2", "--decision", "review-again", "--by", "check:evidence/C1/n7.py", "--why", "x",
                  env=env)
    expect("review-again needs the human", rc != 0 and "human:" in out, out)
    run(p, L, "settle", "C2", "--decision", "review-again", "--by", "human:pat", "--why", "one more look", env=env)
    rc, out = ev("C2", "blue-team", "bt-7", "blueteam/BT007-C2.md", 0, 0)
    expect("after the human's review-again one more report is recorded", rc == 0, out)

    # ---- the review budget: a count since the last progress
    pol.write_text(text.replace("max_reviews_between_progress = 4", "max_reviews_between_progress = 5"))
    time.sleep(1.1)   # records keep whole seconds: progress must not share a second with what came before
    rc, out = run(p, G, "set", "--goal", "prove C3", "--source", "user msg", "--done-when", "claim:C3", env=env)
    expect("the goal is set", rc == 0, out)
    time.sleep(1.1)   # records keep whole seconds
    rc, out = run(p, RV, "check", "--no-usage", env=env)
    expect("setting a goal is progress: the count starts again", rc == 0 and "ok: 0 review" in out, out)
    base("C3", "The cone over the Segre variety is normal")
    base("C4", "The secant variety has the expected dimension")
    (bt / "BT010-C3.md").write_text("# BT010 bundle\n")
    rc, out = ev("C3,C4", "blue-team", "bt-10", "blueteam/BT010-C3.md", 0, 0)
    rc, out = run(p, RV, "status", env=env)
    expect("a bundle report for two claims counts as one review", "blue-team blueteam/BT010-C3.md" in out
           and out.count("BT010") == 1, out)
    rc, out = run(p, RV, "check", "--no-usage", env=env)
    expect("two independent reviews and one bundle report are three reviews", rc == 0 and "ok: 3 review" in out, out)

    def spend():
        k = 0
        rc_, out_ = run(p, RV, "check", "--no-usage", env=env)
        while rc_ == 0 and k < 20:
            k += 1
            n = len(list(bt.glob("BT9*")))
            cid = f"C9{n:02d}"
            (bt / f"BT9{n:02d}-x.md").write_text("# extra\n")
            base(cid, f"Auxiliary statement number {n} about ranks")
            ev(cid, "blue-team", f"bt-9{n}", f"blueteam/BT9{n:02d}-x.md", 0, 0)
            rc_, out_ = run(p, RV, "check", "--no-usage", env=env)
        return rc_, out_

    rc, out = spend()
    expect("at the limit `reviews.py check` says the budget is spent", rc == 2 and "review budget spent" in out
           and "goal.py pause --reason review-budget" in out, out)
    hook_in = {"tool_name": "Task", "tool_input": {"subagent_type": "blue-team", "prompt": "review C3"}, "cwd": str(p)}
    rc, out = run(p, RV, "hook", stdin=json.dumps(hook_in), env=env)
    expect("the hook refuses a blue-team subagent", rc == 2 and "review budget spent" in out, out)
    hook_in["tool_input"]["subagent_type"] = "red-team"
    rc, out = run(p, RV, "hook", stdin=json.dumps(hook_in), env=env)
    expect("and a red-team subagent", rc == 2, out)
    hook_in["tool_input"]["subagent_type"] = "reader"
    rc, out = run(p, RV, "hook", stdin=json.dumps(hook_in), env=env)
    expect("but not the reader", rc == 0, out)
    rc, out = run(p, RV, "hook", stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}), env=env)
    expect("and not other tools", rc == 0, out)
    rc, out = run(p, RV, "hook", stdin="not json", env=env)
    expect("a broken hook input never blocks", rc == 0, out)
    rc, out = run(p, T / "guard_writes.py", stdin=json.dumps({"tool_name": "Agent", "cwd": str(p),
                                                              "tool_input": {"subagent_type": "blue-team"}}),
                  env={**env, "CLAUDE_PROJECT_DIR": str(p)})
    expect("guard_writes (the hook other agent tools reach through hook.py) refuses it too", rc == 2, out)
    run(p, ST, "render", env=env)
    card = (p / "STATE.md").read_text()
    expect("the state card lists the spent budget under Blockers", "review budget spent" in card, card)
    time.sleep(1.1)
    rc, out = run(p, L, "promote", "C4", env=env)
    time.sleep(1.1)   # records keep whole seconds
    expect("promotion still runs while the budget is spent (the reviews it needs were done)", rc == 0, out)
    rc, out = run(p, RV, "check", "--no-usage", env=env)
    expect("a promotion is progress: the count starts again", rc == 0 and "ok: 0 review" in out, out)

    # ---- the pause: only while the budget is spent, with a real report
    rc, out = spend()
    expect("the budget is spent again", rc == 2, out)
    rc, out = run(p, G, "pause", "--reason", "review-budget", "--detail", "reviews took over the session today",
                  env=env)
    expect("the pause needs a report", rc != 0 and "--report" in out, out)
    (p / "plan").mkdir(exist_ok=True)
    (p / "plan/review-status.md").write_text("short\n")
    rc, out = run(p, G, "pause", "--reason", "review-budget", "--detail", "reviews took over the session today",
                  "--report", "plan/review-status.md", env=env)
    expect("a report of a few words is refused", rc != 0 and "40 words" in out, out)
    (p / "plan/review-status.md").write_text(
        "Reviewed: C3 and C4 in one bundle, and eight auxiliary lemmas one by one. What affects correctness: "
        "nothing found in C3 or C4; one gap in C81 about the open set. Open: C81 waits for its fix. Disputed: "
        "none. Next: stop reviewing lemmas on their own, review them with the theorem that uses them.\n")
    rc, out = run(p, G, "pause", "--reason", "review-budget", "--detail", "reviews took over the session today",
                  "--report", "plan/review-status.md", env=env)
    expect("with a report the review-budget pause is recorded and says stop", rc == 0 and "Stop now" in out, out)
    rc, out = run(p, G, "check-stop", env=env)
    expect("the stop hook lets the session stop after it", rc == 0, out)
    time.sleep(1.1)
    run(p, G, "resume", "--by", "human:pat", "--decision", "go on, review only theorems", env=env)
    time.sleep(1.1)   # records keep whole seconds
    rc, out = run(p, RV, "check", "--no-usage", env=env)
    expect("the human's resume starts the count again", rc == 0, out)
    rc, out = run(p, G, "pause", "--reason", "review-budget", "--detail", "reviews took over the session today",
                  "--report", "plan/review-status.md", env=env)
    expect("a review-budget pause is refused while the budget is not spent", rc != 0 and "not spent" in out, out)

    # ---- the token share, read from the session records like usage.py
    pol.write_text(text.replace("max_reviews_between_progress = 4", "max_reviews_between_progress = 0")
                   .replace("min_tokens_for_share = 2000000", "min_tokens_for_share = 1000"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("usage_mod", S / "usage.py")
    um = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(um)
    sess = home / ".claude" / "projects" / um.slug(p.resolve())
    (sess / "s1" / "subagents").mkdir(parents=True)
    t = datetime.now(timezone.utc) + timedelta(seconds=5)

    def msg(i, side, agent, n):
        return json.dumps({"type": "assistant", "timestamp": (t + timedelta(seconds=i)).isoformat(), "cwd": str(p),
                           "isSidechain": side, "agentType": agent,
                           "message": {"id": f"m{i}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0,
                                                                 "cache_creation_input_tokens": 0, "output_tokens": 0}}})
    (sess / "s1.jsonl").write_text("\n".join(msg(i, False, None, 100) for i in range(3)) + "\n")
    rc, out = run(p, RV, "check", env=env)
    expect("with only the main agent's tokens the budget is not spent", rc == 0, out)
    (sess / "s1" / "subagents" / "a.jsonl").write_text("\n".join(msg(10 + i, True, "blue-team", 300) for i in range(3)) + "\n")
    rc, out = run(p, RV, "check", env=env)
    expect("when reviews use more than 40% of the tokens since the last progress the budget is spent",
           rc == 2 and "75%" in out, out)
    rc, out = run(p, RV, "check", "--no-usage", env=env)
    expect("--no-usage reads only the count", rc == 0, out)
    rc, out = run(p, RV, "status", env=env)
    expect("status shows the share", "review share of tokens" in out and "75%" in out, out)

    # ---- fixing counts: the main agent's work after a report with open issues
    base("C77", "The fixing window counts toward the review budget")
    (bt / "BT077-C77.md").write_text("# BT077\n")
    ev("C77", "blue-team", "bt-77", "blueteam/BT077-C77.md", 0, 1)
    t2 = datetime.now(timezone.utc) + timedelta(seconds=30)
    (sess / "s2.jsonl").write_text("\n".join(json.dumps({
        "type": "assistant", "timestamp": (t2 + timedelta(seconds=i)).isoformat(), "cwd": str(p), "isSidechain": False,
        "message": {"id": f"f{i}", "usage": {"input_tokens": 2000, "cache_read_input_tokens": 0,
                                             "cache_creation_input_tokens": 0, "output_tokens": 0}}}) for i in range(3)) + "\n")
    rc, out = run(p, T / "usage.py", "split", env=env)
    expect("usage.py split shows the main agent's work after a report with open issues as fixing",
           rc == 0 and int((re.search(r"fixing\s+(\d+)", out) or [0, 0])[1]) >= 6000
           and re.search(r"review\s+900", out), out)
    rc, out = run(p, RV, "check", env=env)
    expect("and the budget counts review and fixing together", rc == 2 and "fixes they asked for" in out, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
