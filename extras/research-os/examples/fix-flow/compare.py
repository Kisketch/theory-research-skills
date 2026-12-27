#!/usr/bin/env python3
"""The same small project, run on two versions of the skill: from the user's goal to a promoted theorem whose first proof
had a real gap. No model is called: the script plays the agent and the reviewers, so it costs nothing and gives the same
numbers every time. It counts what the tools ask for: commands, printed text, review sessions, and the times the agent is
stopped although it did what the rules say.

    python extras/research-os/examples/fix-flow/compare.py                    # this checkout against the version before the change
    python extras/research-os/examples/fix-flow/compare.py --old <commit>     # needs a clone with history
"""
import argparse, json, os, subprocess, sys, tarfile, tempfile, io
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]


def before() -> str:
    """The last commit with the old rules: the parent of the one that removed references/workflow.md."""
    r = subprocess.run(["git", "log", "-1", "--format=%H", "--diff-filter=D", "--", "research-os/references/workflow.md"],
                       cwd=REPO, capture_output=True, text=True)
    return r.stdout.strip() + "^" if r.stdout.strip() else sys.exit("compare: needs a clone with history, or --old <commit>")


PROOF = "# Proof\n\n" + "\n".join(
    f"Step {i}. For every edge number {i} of the graph the bound of the previous step gives a contribution of at most n over "
    f"two, by the counting argument of the lemma applied to the pair of end points and their common neighbours."
    for i in range(1, 9)) + "\n"


class Run:
    def __init__(self, skill: Path, tmp: Path):
        self.skill, self.p = skill, tmp / "proj"
        self.env = {**os.environ, "HOME": str(tmp / "home")}
        (tmp / "home").mkdir()
        self.new = "recheck_max_change" in (skill / "scripts/ledger.py").read_text()
        self.commands = self.printed = self.full = self.narrow = self.blocked = 0
        self.notes = []
        subprocess.run([sys.executable, str(skill / "scripts/rinit.py"), "new", str(self.p), "--title", "t"], cwd=tmp,
                       env=self.env, capture_output=True, check=True)

    def t(self, tool, *args, count=True, stdin=None):
        r = subprocess.run([sys.executable, str(self.p / "tools/research-os" / f"{tool}.py"), *map(str, args)], cwd=self.p,
                           env=self.env, capture_output=True, text=True, input=stdin)
        if count:
            self.commands += 1
            self.printed += len((r.stdout + r.stderr).encode())
        return r.returncode, r.stdout + r.stderr

    def report(self, name, text):
        f = self.p / "blueteam" / f"{name}.md"
        f.write_text(text)
        return f"blueteam/{name}.md"

    def survey(self, what, *verdict):
        words = [(f"{what} edge bound", "arXiv", "nothing close"), (f"{what} dense graphs", "zbMATH", "nothing close")]
        if self.new:
            return self.t("survey", *what.split(), *[x for w in words for x in ("--search", " | ".join(w))], *verdict)
        ids = [self.t("kb", "add", "search", "--query", q, "--where", w, "--found", f)[1].split()[0] for q, w, f in words]
        return self.t("survey", *what.split(), "--searched", ",".join(ids), *verdict)

    def blue_team(self, n, major):
        rep = self.report(f"BT{n:03d}-T1", f"# BT{n:03d}\nStep 4 counts the common neighbours twice.\nreview/S001: the first "
                          f"step does not follow.\nopen critical 0, open major {major}\n")
        self.t("ledger", "evidence", "T1", "--kind", "blue-team", "--by", f"bt-{n}", "--artifact", rep,
               "--open-critical", 0, "--open-major", major)
        return rep

    def independent(self, n):
        self.full += 1
        self.t("ledger", "evidence", "T1", "--kind", "independent-review", "--by", f"ir-{n}", "--artifact",
               self.report(f"IR{n:03d}-T1", f"# IR{n:03d}\nevery line read\n"), "--artifact", "evidence/T1/proof.md")

    def play(self):
        self.t("goal", "set", "--goal", "prove the edge bound", "--source", "chat", "--done-when", "claim:T1")
        self.t("rlog", "step", "open", "S01", "--title", "bound", "--goal", "prove the edge bound")
        self.survey("step S01", "--verdict", "new", "--reuse", "none: nothing applies")
        for k in (1, 2, 3):
            self.t("rlog", "round", "open", "S01", "--goal", f"count edges, variant {k}")
            self.t("rlog", "attempt", f"S01.R{k:02d}", "--method", ["double counting", "induction on n", "weight shifting"][k - 1],
                   "--result", "worked", "--evidence", "scratch", "--origin", "small cases")
            self.t("rlog", "round", "close", f"S01.R{k:02d}", "--summary", "s", "--next", "n")
            if not self.new:
                self.t("rlog", "render")          # closing a round does it now
        d = self.p / "evidence/T1"
        d.mkdir(parents=True)
        (d / "proof.md").write_text(PROOF)
        (d / "check.py").write_text("assert 2 + 2 == 4\n")
        self.t("ledger", "add", "T1", "--type", "theorem", "--statement", "a graph with P has at most n^2/4 edges",
               "--author", "explorer")
        self.t("ledger", "evidence", "T1", "--kind", "self-check", "--by", "explorer", "--artifact", "evidence/T1/proof.md")
        self.t("ledger", "evidence", "T1", "--kind", "exact-check", "--by", "explorer", "--artifact", "evidence/T1/check.py")
        rc, out = self.t("plant", "make", "--claim", "T1", *(["--builtin"] if self.new else
                         ["--source", "evidence/T1/proof.md", "--auto", "quantifier", "--seed", 1]))
        # the two reviews of the first text: one finds a gap
        self.full += 1
        rep = self.blue_team(1, major=1)
        self.independent(1)
        self.t("plant", "score", "S001", "--report", rep, "--found", "--quote", "the first step does not follow.")
        self.t("rlog", "round", "open", "S01", "--goal", "fix step 4")
        self.t("rlog", "attempt", "S01.R04", "--method", "count each neighbour once", "--result", "worked", "--evidence",
               "proof.md", "--origin", "blue team")
        self.t("rlog", "round", "close", "S01.R04", "--summary", "gap closed", "--next", "re-review")
        # the author fixes the step, as the rules say; then what does the project say about it?
        (d / "proof.md").write_text(PROOF.replace("Step 4. For every", "Step 4. Counting each common neighbour once, for every"))
        rc, out = self.t("state", "start")
        self.start_bytes = len(out.encode())
        self.fails = sum(ln.startswith("FAIL") for ln in out.splitlines())
        self.t("goal", "pause", "--reason", "needs-human", "--detail", "the definition of P needs a decision by the human today",
               "--question", "is P closed under subgraphs? I recommend yes", count=False)
        for _ in range(6):                                 # a valid pause is on record: every stop should be let through
            self.blocked += '"block"' in self.t("stop_gate", count=False, stdin=json.dumps({"session_id": "s", "cwd": str(self.p)}))[1]
        self.narrow += 1
        self.blue_team(2, major=0)
        self.survey("novelty T1", "--verdict", "new")
        for i in (2, 3):
            rc, out = self.t("ledger", "promote", "T1")
            if rc == 0:
                break
            self.notes.append("promotion after the re-review refused: " + "; ".join(
                x.strip(" -") for x in out.splitlines() if "missing evidence" in x or "is required" in x)[:160])
            self.t("ledger", "evidence", "T1", "--kind", "self-check", "--by", "explorer", "--artifact", "evidence/T1/proof.md")
            self.independent(i)
        self.promoted = rc == 0
        tpl = self.skill / "templates/project"
        self.rules = (tpl / "CLAUDE.md").stat().st_size
        self.router = (self.skill / "SKILL.md").stat().st_size
        self.refs = sum((self.skill / "references" / f).stat().st_size for f in ("workflow.md", "review.md", "roles.md", "persistence.md")
                        if (self.skill / "references" / f).exists())
        self.size = sum(f.stat().st_size for f in self.skill.rglob("*") if f.is_file() and "__pycache__" not in f.parts)
        return self


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        tar = subprocess.run(["git", "archive", a.old or before(), "research-os"], cwd=REPO, capture_output=True)
        if tar.returncode:
            sys.exit(f"compare: no commit {a.old} in this clone ({tar.stderr.decode().strip()})")
        with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as t:
            t.extractall(tmp / "old", filter="data")
        for d in ("a", "b"):
            (tmp / d).mkdir()
        old, new = Run(tmp / "old/research-os", tmp / "a").play(), Run(REPO / "research-os", tmp / "b").play()
    rows = [("full review sessions until the theorem is promoted", "full"), ("narrow re-reviews", "narrow"),
            ("FAIL lines at session start after a correct fix", "fails"),
            ("stops refused out of 6, with a valid pause on record", "blocked"),
            ("tool commands", "commands"), ("bytes the tools printed", "printed"),
            ("rules sent with every request (CLAUDE.md, bytes)", "rules"), ("router (SKILL.md, bytes)", "router"),
            ("workflow, review, roles and goal texts (bytes)", "refs"), ("installed skill (bytes)", "size")]
    print(f"{'':58s}{'before':>10s}{'after':>10s}")
    for label, k in rows:
        print(f"{label:58s}{getattr(old, k):10d}{getattr(new, k):10d}")
    print(f"{'theorem promoted':58s}{str(old.promoted):>10s}{str(new.promoted):>10s}")
    for n in old.notes:
        print("before: " + n)
    for n in new.notes:
        print("after: " + n)


if __name__ == "__main__":
    main()
