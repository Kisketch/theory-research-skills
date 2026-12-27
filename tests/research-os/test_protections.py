#!/usr/bin/env python3
"""What the user asked the suite to protect, each stated once in the rules every session reads and enforced by a tool.

The rules were cut to less than half on 2026-12-27. This test is what keeps a later cut honest: each row names a
protection, words that must stand in the project's CLAUDE.md (or the file named), and code that enforces it (the
behaviour itself is tested in the test named in the last column). It also keeps the rules short and in one place: a size
limit, no rule file that contradicts policy.toml, and no reference to a file that is gone.
Run: python tests/research-os/test_protections.py (no pytest needed)."""
import re, sys, tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SK = REPO / "research-os"
TPL = SK / "templates/project"
fails = 0


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip()[:900])


claude = (TPL / "CLAUDE.md").read_text()
flat = " ".join(claude.split())
code = lambda f: (SK / "scripts" / f).read_text()

# (protection, words in CLAUDE.md, script, words in the script, the test of the behaviour)
ROWS = [
    ("the goal is the only finish line", ["only finish line", "goal.py check-stop"], "stop_gate.py", '"block"', "test_goal"),
    ("a safety stop is never worked around", ["safety-stop", "MUST NOT retry it"], "goal.py", "safety-stop", "test_goal"),
    ("survey before working, known results first", ["Look before you work", "survey.py step", "known result first"],
     "rlog.py", "gate_step", "test_survey"),
    ("sources are graded, unreviewed ones are no basis", ["unchecked preprint is a lead"], "ledger.py", "accept_standing",
     "test_literature"),
    ("failures are recorded with their cause", ["--why", "--lesson", "not the symptom"], "rlog.py", "NEEDS_WHY", "test_tools"),
    ("three uses of one method ask for the general form", ["third use", "general form", "closest known theorem"],
     "generalize.py", "induction_due", "test_integrity"),
    ("a line of attack needs a reason and has limits", ["--why-it-could-work", "kill criteria"], "bets.py",
     "max_rounds_per_bet", "test_bets"),
    ("no endless trial and error", ["max_rounds_without_progress", "step-back"], "goal.py", "progress_gate", "test_goal"),
    ("results only through the gate", ["written only by `ledger.py promote`"], "guard_writes.py", '"results/"', "test_tools"),
    ("a statement is not weakened to make a proof pass", ["MUST NOT weaken", "WEAKENED"], "ledger.py", "lock_statements",
     "test_lock_seed"),
    ("the newest stable Lean, read from the release pages", ["newest stable release", "never from memory",
     "never a release candidate or nightly"], "lean_audit.py", "UNSTABLE", "test_lean_version"),
    ("a Lean proof counts only after verify", ["`lean_audit.py verify` prints PASS"], "ledger.py", "formal_report_ok",
     "test_tools"),
    ("reviews only at milestones and only for correctness", ["Fix only critical and major issues", "do not fix them now",
     "Never for a wording"], "reviews.py", "max_reviews_between_progress", "test_lean_review"),
    ("a fix gets one narrow re-review, not a new full one", ["one `recheck` of the changed lines"], "ledger.py", "carries",
     "test_fix_flow"),
    ("the reviewer is tested with a planted error", ["planted error"], "plant.py", "trusted", "test_lock_seed"),
    ("nothing the project made is deleted", ["never deleted, emptied or moved out", "keep.py archive"], "guard_writes.py",
     "DELETE", "test_keep"),
    ("drafts and derivations go to their own file first", ["keep.py draft", "replace a file with a summary"], "keep.py",
     "report_problems", "test_backup"),
    ("runs are kept with command, seed and output", ["keep.py run --name"], "keep.py", "cmd_run", "test_keep"),
    ("two methodology halves, own findings after review, nothing trivial", ["prior work, collected once", "own findings",
     "constant factor"], "kb.py", "write_chain", "test_tools"),
    ("strong work stays on the strongest model", ["stay on the strongest model", "`reader` subagent"], "", "", ""),
    ("the start of every request stays fixed", ["MUST NOT edit this file"], "state.py", "stable_findings", "test_state"),
    ("anything that leaves the folder is the human's decision", ["anything that leaves this folder", "costs money"], "", "",
     ""),
    ("the paper claims no more than the ledger", ["paper_claims.py", "% claim: C###"], "paper_claims.py", "P2",
     "test_integrity"),
]
for name, words, script, needle, test in ROWS:
    lost = [w for w in words if w not in flat]
    enforced = not script or needle in code(script)
    tested = not test or (REPO / f"tests/research-os/{test}.py").exists()
    expect(f"{name}", not lost and enforced and tested, f"not in CLAUDE.md: {lost}; {script}: {enforced}; {test}: {tested}")
    for w in words[:1]:
        expect(f"  ... stated once", flat.count(w) == 1 or len(w) < 14, f"{w!r}: {flat.count(w)} times")

# ---- short, and the same numbers everywhere
size = len(claude.encode())
expect(f"CLAUDE.md, sent with every request, is under 11 kB ({size} bytes)", size < 11_000)
pol = tomllib.loads((TPL / "policy.toml").read_text())
vals = {k: v for sec in pol.values() if isinstance(sec, dict) for k, v in sec.items() if isinstance(v, (int, float))
        and not isinstance(v, bool)}
wrong = []
for f in [TPL / "CLAUDE.md", SK / "SKILL.md", *sorted((SK / "references").glob("*.md")), *sorted((SK / "modules").glob("*/GUIDE.md"))]:
    for m in re.finditer(r"`(?:\[\w+\] )?(\w+)`[^`.;:|]{0,12}?\((?:default )?(\d+(?:\.\d+)?)(%?)\)", f.read_text()):
        k, v = m.group(1), float(m.group(2)) / (100 if m.group(3) else 1)
        if k in vals and float(vals[k]) != v:
            wrong.append(f"{f.name}: {k} ({m.group(2)}{m.group(3)}), policy.toml has {vals[k]}")
expect("a limit quoted in the texts is the one in policy.toml", not wrong, wrong)
unused = [k for k in vals if not any(k in p.read_text() for p in (SK / "scripts").glob("*.py"))]
expect("every number in policy.toml is read by a tool", not unused, unused)
gone = [w for w in ("workflow.md", "exploration_window") for f in (SK).rglob("*.md") if w in f.read_text()]
expect("no text names a file or a setting that was removed", not gone, gone)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
