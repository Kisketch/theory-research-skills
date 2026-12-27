#!/usr/bin/env python3
"""How much a session reads at start: the old routine against `state.py start`, on a project with a history.

    python measure.py /tmp/session-start [--rounds 40]

Builds a made-up project with many rounds, attempts, claims and methodology entries (generic content, nothing
real), then runs `state.py cost`. Prints the table that README.md quotes.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[3] / "research-os"
dest = Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/session-start").resolve()
rounds = int(sys.argv[sys.argv.index("--rounds") + 1]) if "--rounds" in sys.argv else 40
if dest.exists():
    shutil.rmtree(dest)
py = sys.executable
subprocess.run([py, SKILL / "scripts/rinit.py", "new", dest, "--title", "A long project"], check=True,
               capture_output=True)
T = dest / "tools/research-os"
# a made-up history of failed probes; the limits on such a history are not what is measured here
pol = dest / "policy.toml"
pol.write_text(pol.read_text().replace("max_probes_per_step = 4", "max_probes_per_step = 0")
               .replace("max_rounds_without_progress = 8", "max_rounds_without_progress = 0"))


def sh(*a):
    subprocess.run([py, *map(str, a)], cwd=dest, check=True, capture_output=True)


sh(T / "goal.py", "set", "--goal", "settle the open case", "--source", "demo", "--done-when", "claim:C001")
step = 0
for r in range(rounds):
    if r % 5 == 0:
        step += 1
        if step > 1:
            sh(T / "rlog.py", "step", "close", f"S{step - 1:02d}", "--outcome", "done")
        sh(T / "rlog.py", "step", "open", f"S{step:02d}", "--title", f"part {step}", "--goal", f"sub-goal {step}")
        sh(T / "survey.py", "step", f"S{step:02d}", "--not-needed", "measurement fixture")
    sh(T / "rlog.py", "round", "open", f"S{step:02d}", "--goal", f"try route {r}")
    rid = f"S{step:02d}.R{r % 5 + 1:02d}"
    for k in range(3):
        sh(T / "rlog.py", "attempt", rid, "--method", f"method {r}.{k}: reduce to the case {k} and bound it",
           "--pattern", f"route {r} variant {k}", "--result", "failed", "--why", f"the bound in case {k} loses a factor that the next case needs",
           "--lesson", f"keep the factor from case {k}; the reduction is fine")
    sh(T / "rlog.py", "round", "close", rid, "--summary", f"route {r} fails at the same factor; credence down",
       "--next", f"try route {r + 1} that keeps the factor")
    if r % 2 == 0:
        sh(T / "ledger.py", "add", f"C{r // 2 + 1:03d}", "--type", "lemma", "--author", "agent-A",
           "--statement", f"case {r} bound holds with constant {r + 2}")
    if r % 3 == 0:
        sh(T / "kb.py", "add", "case", "--title", f"route {r} lost a factor", "--situation", "bounding case by case",
           "--tried", f"route {r}", "--outcome", "failed", "--why", "a factor lost in the reduction",
           "--lesson", "keep the factor", "--source", f"{rid}.A1")
sh(T / "rlog.py", "render")
sh(T / "kb.py", "render")
out = subprocess.run([py, T / "state.py", "cost", "--skill", SKILL / "SKILL.md"], cwd=dest, capture_output=True,
                     text=True).stdout
print(f"project: {rounds} rounds, {rounds * 3} attempts, {rounds // 2} claims")
print(out, end="")
