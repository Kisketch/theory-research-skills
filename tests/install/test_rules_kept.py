#!/usr/bin/env python3
"""No rule or check was dropped when the separate skills became modules of research-os.

For each skill as it was on the main branch before the merge (its SKILL.md and every Markdown reference
file), every rule line (MUST, NEVER, numbered checks, table rows, list items) must still be in the module,
after the path and name changes are undone. Lines that only named the old skill (front matter) are skipped.
Needs a git clone with the history (it compares with the last commit before the merge). Run: python tests/install/test_rules_kept.py
"""
import re, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True, check=True).stdout


def base():
    """The last commit that still had the separate skills: the parent of the commit that removed them."""
    gone = git("log", "--diff-filter=D", "-1", "--format=%H", "--", "lean-formal/SKILL.md").strip()
    if not gone:
        sys.exit("no commit in this clone removes lean-formal/SKILL.md; pass the commit to compare with")
    return gone + "^"


BASE = sys.argv[1] if len(sys.argv) > 1 else base()
MOD = {"lean-formal": "lean", "research-blueteam": "blueteam", "research-redteam": "redteam",
       "paper-craft": "paper", "paper-latex": "latex", "paper-data": "data", "paper-blender": "blender",
       "paper-venue-style": "venue", "model-paper": "model-paper"}


def norm(s):
    s = s.replace("<this skill>/", "")
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " IMG ", s)                         # an image link (before)
    s = re.sub(r"\(picture in the repository, not installed: `[^`]*`\)", " IMG ", s)   # the same image (now)
    s = re.sub(r"\b(the )?`?(lean|blueteam|redteam|paper|latex|data|blender|venue|model-paper|methods|math-check)`? "
               r"(module|modules)\b", " P ", s)        # "the `latex` module" = "paper-latex"
    s = re.sub(r"`[^`]*`", " P ", s)                     # paths and names inside backticks

    s = re.sub(r"\]\([^)]*\)", "](P)", s)                 # link targets
    s = re.sub(r"\b(" + "|".join(map(re.escape, MOD)) + r"|research-os)\b", " P ", s)
    s = re.sub(r"[A-Za-z0-9_./<>-]*(/|\.md|\.py)[A-Za-z0-9_./-]*", " P ", s)   # bare paths
    s = re.sub(r"\b(the|module|modules|skill|skills|'s)\b", " ", s, flags=re.I)  # "the paper-craft skill" = "the paper module"
    s = " ".join(s.split()).lower().rstrip(".,;:")
    return re.sub(r"(\bp\b ?)+", "p ", s).strip()


# Lines changed on purpose in this change, each with where the rule now is.
CHANGED = {
    "with `lean-mwe`; rule out a version problem": "modules/lean/references/proving.md section 6 (minimal example, version check)",
    "| `scripts/make_gallery.py` | Redraws every picture": "the picture script moved to extras/venue/make_gallery.py",
    # 2026-12-22: a KILL ends a line; no rebuttal probe (one more try) without a new reason it could work
    "4. **Do not soften.**": "renumbered to 5 after the new rule 4 (ask for the mechanism)",
    "or ran a rebuttal probe after a KILL": "modules/redteam/GUIDE.md section 2: revised only with a new reason",
    "the test the explorer can run as a rebuttal probe": "redteam-review.md: the test that would show the objection wrong",
    "Response (rebuttal probe / revised / dropped / accepted)": "redteam-review.md: revised with a new reason / dropped / accepted",
    # 2026-12-26: the issue table of a blue-team report gains an Impact column (what stops holding if it is real)
    "| ID | Level | Location | Problem | How to reproduce | Suggested fix | Status |": "blueteam-report.md: same columns plus Impact",
    "| BT###-1 | major | proof.md, step 3 | | | | open |": "blueteam-report.md: the example row with the Impact column",
    # 2026-12-27: one path from a review to a promoted claim (references/review.md section 2); reports are never edited
    "4. **Write only to your own places.** The report goes in": "same rule, and an independent review goes in IR###-C###.md",
    "- **Fixed**: say what was changed and attach new evidence.": "same rule, and all issues are fixed in one pass, in place",
    "- Before every `promote` (for the claim types that policy requires)": "references/review.md section 1 (when)",
    "- Before a claim is written into a paper, if it has changed": "ledger.py promote: a proof changed after its last review is refused",
    "- When a result contradicts the literature or intuition": "blueteam GUIDE section 7, last paragraph",
    "- Run the three checkers and fix every finding": "paper GUIDE section 5: paper_check.py runs every checker",
    "| ID | Response type (fixed / rebutted / accepted as limitation) |": "the answer goes in evidence/C###/response-BT###.md",
}
RULE = re.compile(r"(MUST|NEVER|never|must not|\bdo not\b|^\s*\d+\.|^\s*[-*] |^\s*\|)")
fails, checked = 0, 0
for skill, mod in MOD.items():
    files = [f for f in git("ls-tree", "-r", "--name-only", BASE, skill).split()
             if f.endswith(".md") and "/examples/" not in f and "/gallery/" not in f]
    new_text = "\n".join(p.read_text(errors="ignore") for p in (REPO / "research-os" / "modules" / mod).rglob("*.md"))
    lines = [norm(l) for l in new_text.splitlines()]
    have = set(lines)
    joined = " ".join(lines)                              # a rule that was reflowed or extended in place
    lost = []
    for f in files:
        body = git("show", f"{BASE}:{f}")
        if f.endswith("SKILL.md"):
            body = body.split("\n---\n", 1)[1] if body.startswith("---") else body
        for line in body.splitlines():
            if len(line.strip()) < 12 or not RULE.search(line):
                continue
            checked += 1
            k = norm(line)
            if k not in have and k not in joined and not any(k in line for k in CHANGED):
                lost.append(f"{f}: {line.strip()[:110]}")
    print(("ok   " if not lost else "FAIL ") + f"{skill} -> modules/{mod}: every rule line kept")
    for x in lost[:8]:
        print("     lost: " + x)
    fails += bool(lost)
print(f"{checked} rule lines checked; {fails} failure(s)")
sys.exit(1 if fails else 0)
