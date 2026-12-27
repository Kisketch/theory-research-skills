#!/usr/bin/env python3
"""Self-test for bets.py and its gate in rlog.py. Run: python tests/research-os/test_bets.py (no pytest needed)."""
import json, os, re, subprocess, sys, tempfile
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
        print("     " + out.strip().replace("\n", "\n     ")[:800])


MECH = ["--why-it-could-work", "flag algebras gave the sharp Turan density for K4 minus an edge, and this "
        "problem has the same local structure at n = 5"]
OBJ = ["the bound at n = 5 is 0.31 and flag bounds improve slowly in n",
       "solver memory grows about eight times per step of n",
       "the extremal construction is not a blow-up so the method may stall"]


def objections(*extra):
    out = []
    for o in list(OBJ) + list(extra):
        out += ["--objection", o]
    return out


def new_project(tmp, name, policy_extra=""):
    p = Path(tmp) / name
    rc, out = run(tmp, S / "rinit.py", "new", p, "--title", "t")
    assert rc == 0, out
    if policy_extra:
        pol = p / "policy.toml"
        txt = pol.read_text()
        for line in policy_extra.strip().splitlines():
            key = line.split("=")[0].strip()
            txt = re.sub(rf"(?m)^{key}\s*=.*$", line, txt)
        pol.write_text(txt)
    return p


with tempfile.TemporaryDirectory() as tmp:
    p = new_project(tmp, "proj", "max_rounds_without_progress = 0")
    T = p / "tools/research-os"
    B, R = T / "bets.py", T / "rlog.py"
    expect("rinit copies bets.py", B.exists())
    expect("project has the red-team subagent and redteam/",
           (p / ".claude/agents/red-team.md").exists() and (p / "redteam/README.md").exists())
    expect("policy.toml has a [bets] section", "[bets]" in (p / "policy.toml").read_text())

    def round_on(bet=None, goal="g"):
        args = ["round", "open", "S01", "--goal", goal] + (["--bet", bet] if bet else [])
        rc, out = run(p, R, *args)
        if rc == 0:
            rid = out.splitlines()[0].strip()
            run(p, R, "attempt", rid, "--method", "m", "--result", "partial", "--why", "w", "--lesson", "l")
            run(p, R, "round", "close", rid, "--summary", "s", "--next", "n")
        return rc, out

    run(p, R, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(p, R.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    base = ["open", "B01", "--title", "Flag algebra bound", "--plan", "SDP on flags", "--deliver", "bound < 0.28",
            "--upside", "beats 0.30", "--budget", "4", "--milestone", "bound < 0.30 at n = 6"]
    rc, out = run(p, B, *base, "--p", "0.3", "--kill-if", "no bound below 0.30 at n = 6")
    expect("open refuses a bet without a reason it could work", rc != 0 and "why-it-could-work" in out, out)
    rc, out = run(p, B, *base, "--p", "0.3", "--kill-if", "k", "--why-it-could-work", "it might pay off big")
    expect("open refuses hope as a reason", rc != 0 and "12 words" in out, out)
    base += MECH
    rc, out = run(p, B, *base, "--p", "0.3")
    expect("open refuses a bet without kill criteria", rc != 0 and "kill-if" in out, out)
    rc, out = run(p, B, *base, "--p", "1.2", "--kill-if", "x")
    expect("open refuses p outside (0, 1)", rc != 0, out)
    rc, out = run(p, B, *base, "--p", "0.3", "--kill-if", "no bound below 0.30 at n = 6")
    expect("open records a bet", rc == 0 and "B01" in out, out)

    rc, out = round_on(None)
    expect("a probe (round without --bet) is allowed", rc == 0, out)
    rc, out = round_on("B09")
    expect("round on an unknown bet is refused", rc != 0, out)
    rc, out = round_on("B01")
    expect("first round on a bet is free", rc == 0 and "free round" in out, out)
    rc, out = round_on("B01")
    expect("second round is free too (free_rounds = 2)", rc == 0 and "free round 2 of 2" in out, out)
    rc, out = round_on("B01")
    expect("third round refused before a red-team review", rc != 0 and "red team" in out, out)
    rc, out = run(p, B, "allow", "B01")
    expect("allow says no with exit code 2", rc == 2 and out.startswith("no:"), out)

    def rvf(bet):
        return ["review", bet, "--p-fail", "0.8", "--test", "run n = 6 with symmetry reduction"]
    rv = rvf("B01")
    rc, out = run(p, B, *rv, "--by", "someone", "--verdict", "kill", *objections())
    expect("review refuses a reviewer not named red-team-*", rc != 0, out)
    rc, out = run(p, B, *rv, "--by", "red-team-x", "--verdict", "kill", "--objection", OBJ[0], "--objection", OBJ[1])
    expect("review refuses fewer than min_objections", rc != 0 and "at least 3" in out, out)
    rc, out = run(p, B, *rv, "--by", "red-team-x", "--verdict", "kill", "--objection", OBJ[0], "--objection", OBJ[1],
                  "--objection", "too risky")
    expect("review refuses a vague objection", rc != 0 and "no mechanism" in out, out)
    rc, out = run(p, B, *rv, "--by", "red-team-x", "--verdict", "go", *objections())
    expect("GO without --relied-on is refused", rc != 0 and "relied-on" in out, out)
    rc, out = run(p, B, *rv, "--by", "red-team-x", "--verdict", "kill", *objections(), "--report", "redteam/none.md")
    expect("review refuses a missing report file", rc != 0 and "report not found" in out, out)
    (p / "redteam/RT001-B01.md").write_text("# RT001\n")
    rc, out = run(p, B, *rv, "--by", "red-team-x", "--verdict", "kill", *objections(), "--report", "redteam/RT001-B01.md")
    expect("KILL recorded", rc == 0 and "KILL" in out, out)
    rc, out = round_on("B01")
    expect("no round after a KILL until the explorer responds", rc != 0 and "respond" in out, out)
    rc, out = run(p, B, "respond", "B01", "--action", "probe", "--text", "run the red team's test")
    expect("a KILL is not answered with one more try (no rebuttal probe)", rc != 0, out)
    rc, out = run(p, B, "respond", "B01", "--action", "revise", "--text", "smaller", "--budget", "4")
    expect("after a KILL a revision needs a new reason it could work", rc != 0 and "why-it-could-work" in out, out)
    rc, out = run(p, B, "respond", "B01", "--action", "revise", "--text", "answer objection 1",
                  "--why-it-could-work", "symmetry reduction removes the factor eight in memory, and the bound at "
                  "n = 5 already improved by 0.01 over n = 4, so n = 6 should reach 0.297")
    expect("a revision with a new mechanism is recorded", rc == 0, out)
    rc, out = round_on("B01")
    expect("no round after the revision until re-reviewed", rc != 0 and "re-review" in out, out)
    rc, out = run(p, B, *rv, "--by", "red-team-y", "--verdict", "go", "--relied-on", "S01.R04.A1 bound 0.297")
    expect("a re-review still needs at least one objection", rc != 0 and "at least 1" in out, out)
    rc, out = run(p, B, *rv, "--by", "red-team-y", "--verdict", "go", "--objection", OBJ[1],
                  "--relied-on", "S01.R04.A1 bound 0.297")
    expect("GO after the revision", rc == 0 and "GO" in out, out)
    rc, out = round_on("B01")
    expect("GO grants rounds up to the budget (free rounds count)", rc == 0 and "round 3 of 4" in out, out)
    rc, out = round_on("B01")
    rc, out = run(p, B, "status", "B01")
    expect("status shows rounds used and verdict", "4/4 rounds" in out and "GO" in out, out)
    rc, out = round_on("B01")
    expect("round refused once granted rounds are spent", rc != 0 and "spent" in out, out)
    rc, out = run(p, B, *rv, "--by", "red-team-y", "--verdict", "go", *objections(), "--relied-on", "milestone met")
    expect("a second GO without --extend is refused", rc != 0 and "extend" in out, out)
    rc, out = run(p, B, *rv, "--by", "red-team-y", "--verdict", "go", *objections(), "--relied-on", "milestone met",
                  "--extend", "1")
    expect("extension GO recorded", rc == 0, out)
    rc, out = round_on("B01")
    expect("extension allows exactly the extra round", rc == 0, out)
    rc, out = round_on("B01")
    expect("and no more", rc != 0, out)
    rc, out = run(p, B, "close", "B01", "--outcome", "paid", "--why", "w", "--lesson", "l")
    expect("a paid bet needs evidence", rc != 0, out)
    rc, out = run(p, B, "close", "B01", "--outcome", "paid", "--why", "bound held", "--lesson", "symmetry first",
                  "--evidence", "C004")
    expect("bet closed as paid", rc == 0, out)
    rc, out = round_on("B01")
    expect("no round on a closed bet", rc != 0 and "closed" in out, out)

    # Two KILLs in a row park a bet; REVISE needs a revision; kill criteria close it.
    BET = "B02"
    run(p, B, "open", "B02", "--title", "Entropy route", "--plan", "p", "--deliver", "d", "--upside", "u", "--p", "0.2",
        "--budget", "2", "--kill-if", "k", "--milestone", "m", *MECH)
    round_on("B02")
    run(p, B, *rvf(BET), "--by", "red-team-x", "--verdict", "kill", *objections())
    run(p, B, "respond", "B02", "--action", "revise", "--text", "t", *MECH)
    run(p, B, *rvf(BET), "--by", "red-team-x", "--verdict", "kill", *objections())
    rc, out = round_on("B02")
    expect("two KILLs in a row park the bet", rc != 0 and "KILL" in out.upper() and "parked" in out, out)
    BET = "B03"
    run(p, B, "open", "B03", "--title", "Counting", "--plan", "p", "--deliver", "d", "--upside", "u", "--p", "0.4",
        "--budget", "2", "--kill-if", "k", "--milestone", "m", *MECH)
    round_on("B03")
    run(p, B, *rvf(BET), "--by", "red-team-x", "--verdict", "revise", *objections())
    rc, out = run(p, B, "respond", "B03", "--action", "probe", "--text", "t")
    expect("probe is not a response at all any more", rc != 0, out)
    rc, out = run(p, B, "respond", "B03", "--action", "revise", "--text", "t")
    expect("a revision must change something", rc != 0, out)
    rc, out = run(p, B, "respond", "B03", "--action", "revise", "--text", "smaller", "--budget", "2",
                  "--kill-if", "no gain at n = 4")
    expect("revision recorded", rc == 0, out)
    rc, out = round_on("B03")
    expect("no round after a revision until re-reviewed", rc != 0 and "re-review" in out, out)
    rc, out = run(p, B, "kill", "B03", "--fired", "no gain at n = 4 (S01.R09.A1)", "--why", "w", "--lesson", "l")
    expect("kill closes the bet", rc == 0 and "killed" in out, out)
    rc, out = run(p, B, "review", "B01", "--by", "red-team-x", "--verdict", "go", "--p-fail", "0.5", *objections(),
                  "--test", "t", "--relied-on", "r")
    expect("a closed bet cannot be reviewed", rc != 0 and "closed" in out, out)

    rc, out = run(p, B, "calibration")
    expect("calibration reports explorer and red team", "closed bets" in out and "red team" in out, out)
    rc, out = run(p, R, "check")
    expect("rlog check is clean with bet events in the log", rc == 0, out)
    rc, out = run(p, B, "check")
    expect("bets check runs", rc == 0 and "bets," in out, out)
    run(p, R, "render")
    expect("LOG.md shows the bet of each round", "- Bet: B01" in (p / "log/LOG.md").read_text())

    ev = p / "log/events.jsonl"
    good = ev.read_text()
    ev.write_text(good.replace('"budget": 4', '"budget": 30'))
    rc, out = run(p, R, "check")
    expect("editing a bet's budget by hand is detected", rc != 0, out)
    ev.write_text(good)

    # Exploration warning and the hard cap.
    q = new_project(tmp, "proj2", "max_rounds_per_bet = 3\nexploration_window = 3")
    Bq, Rq = q / "tools/research-os/bets.py", q / "tools/research-os/rlog.py"
    run(q, Rq, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(q, Rq.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    run(q, Bq, "open", "B01", "--title", "t", "--plan", "p", "--deliver", "d", "--upside", "u", "--p", "0.5",
        "--budget", "10", "--kill-if", "k", "--milestone", "m", *MECH)
    run(q, Rq, "round", "open", "S01", "--goal", "g", "--bet", "B01")
    run(q, Bq, "review", "B01", "--by", "red-team-x", "--verdict", "go", "--p-fail", "0.4", *objections(),
        "--test", "t", "--relied-on", "small cases")
    for _ in range(2):
        rc, out = run(q, Rq, "round", "open", "S01", "--goal", "g", "--bet", "B01")
    rc, out = run(q, Bq, "status")
    expect("status warns when every recent round went to one bet, and asks for a reason, not a switch",
           "warn" in out and "best use of time" in out and "not required" in out, out)
    rc, out = run(q, Rq, "round", "open", "S01", "--goal", "g", "--bet", "B01")
    expect("hard cap stops a bet even inside its GO", rc != 0 and "hard cap" in out, out)
    rc, out = run(q, Bq, "extend", "B01", "--by", "agent", "--rounds", "2", "--reason", "r")
    expect("only the human can extend past the cap", rc != 0, out)
    rc, out = run(q, Bq, "extend", "B01", "--by", "human:reviewer", "--rounds", "1", "--reason", "close to done")
    expect("human extension recorded", rc == 0, out)
    rc, out = run(q, Rq, "round", "open", "S01", "--goal", "g", "--bet", "B01")
    expect("human extension allows another round", rc == 0, out)

    # Probes: a run of failed probes on one step stops; a worked attempt resets the count.
    z = new_project(tmp, "proj3")
    Rz = z / "tools/research-os/rlog.py"
    run(z, Rz, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(z, Rz.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    outs = []
    for i in range(5):
        rc, out = run(z, Rz, "round", "open", "S01", "--goal", f"variant {i}")
        outs.append((rc, out))
        if rc == 0:
            rid = out.splitlines()[0].strip()
            run(z, Rz, "attempt", rid, "--method", f"variant {i}", "--result", "failed", "--why", "w", "--lesson", "l")
            run(z, Rz, "round", "close", rid, "--summary", "s", "--next", "n")
    expect("four failed probes in a row are allowed, the fifth is refused with a reason",
           all(rc == 0 for rc, _ in outs[:4]) and outs[4][0] != 0 and "why-it-could-work" in outs[4][1]
           and "step back" in outs[4][1], outs[4][1])
    z2 = new_project(tmp, "proj4")
    Rz2 = z2 / "tools/research-os/rlog.py"
    run(z2, Rz2, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(z2, Rz2.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    rcs = []
    for i in range(6):
        rc, out = run(z2, Rz2, "round", "open", "S01", "--goal", f"case {i}")
        rcs.append(rc)
        rid = out.splitlines()[0].strip()
        res = ["--result", "worked", "--evidence", "case closed"] if i == 2 else ["--result", "failed", "--why", "w", "--lesson", "l"]
        run(z2, Rz2, "attempt", rid, "--method", f"case {i}", *res)
        run(z2, Rz2, "round", "close", rid, "--summary", "s", "--next", "n")
    expect("a worked attempt resets the probe count", rcs == [0] * 6, str(rcs))

    # The write guard lets bets.py through and still blocks hand edits.
    G = q / "tools/research-os/guard_writes.py"
    call = lambda cmd: run(q, G, stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}))
    rc_ok, out_ok = call("python tools/research-os/bets.py status > /dev/null")
    rc_bad, out_bad = call("echo x >> log/events.jsonl")
    expect("guard allows bets.py and blocks direct log writes", rc_ok == 0 and rc_bad != 0, out_ok + out_bad)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
