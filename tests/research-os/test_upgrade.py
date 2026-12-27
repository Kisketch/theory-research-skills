#!/usr/bin/env python3
"""Self-test for `rinit.py upgrade` and the environment check.

The upgrade part builds a project with the research-os of the last commit that still had the separate skills
(taken from git history), edits it the way a user would, upgrades it with this version, and checks that the
new tools and rules arrive while the user's edits, settings, Lean files and figures stay. Without git history
it says so and skips that part. Run: python tests/research-os/test_upgrade.py (no pytest needed)."""
import hashlib, json, os, subprocess, sys, tarfile, tempfile, io, tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
S = REPO / "research-os" / "scripts"
fails = 0


def run(cwd, *args, env=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, env=env)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:1200])


def tree_hash(p: Path):
    h = hashlib.sha256()
    for f in sorted(x for x in p.rglob("*") if x.is_file()):
        h.update(str(f.relative_to(p)).encode()); h.update(f.read_bytes())
    return h.hexdigest()


def old_skill(tmp: Path):
    try:
        gone = subprocess.run(["git", "log", "--diff-filter=D", "-1", "--format=%H", "--", "lean-formal/SKILL.md"],
                              cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
        if not gone:
            return None
        data = subprocess.run(["git", "archive", gone + "^", "research-os"], cwd=REPO, capture_output=True,
                              check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    tarfile.open(fileobj=io.BytesIO(data)).extractall(tmp / "old")
    return tmp / "old" / "research-os"


with tempfile.TemporaryDirectory() as t:
    tmp = Path(t)
    # ---------------- history.json covers the current templates
    hist = json.loads((REPO / "research-os/templates/history.json").read_text())
    tpl = REPO / "research-os/templates/project"
    stale = [str(f.relative_to(tpl)) for f in tpl.rglob("*") if f.is_file()
             and hashlib.sha256(f.read_bytes()).hexdigest() not in hist["files"].get(str(f.relative_to(tpl)), [])]
    expect("templates/history.json lists every current template file (else run extras/maintainer/template_history.py)",
           not stale, stale)

    old = old_skill(tmp)
    if old is None:
        print("skip upgrade checks: this clone has no git history with the separate skills")
    else:
        U = S / "rinit.py"
        for name in ("p1", "p2"):
            run(tmp, old / "scripts/rinit.py", "new", tmp / name, "--title", "T")
        p1, p2 = tmp / "p1", tmp / "p2"
        # the user's work and edits
        with open(p1 / "CLAUDE.md", "a") as f:
            f.write("\n## My rule\nAlways use exact arithmetic.\n")
        c2 = (p2 / "CLAUDE.md").read_text().replace("## B.", "## B. (my note: rounds are short)\n\n## B.", 1)
        (p2 / "CLAUDE.md").write_text(c2)
        (p1 / "formal/Formal").mkdir(parents=True, exist_ok=True)
        (p1 / "formal/Formal/Main.lean").write_text("theorem t : 1 + 1 = 2 := rfl\n")
        (p1 / "scratch/figures/sweep.png").write_bytes(b"\x89PNG fake")
        (p1 / "RESEARCH.md").write_text((p1 / "RESEARCH.md").read_text() + "\nMy definitions.\n")
        s = json.loads((p1 / ".claude/settings.json").read_text())
        s["permissions"] = {"allow": ["Bash(lake build)"]}
        s["hooks"].setdefault("PostToolUse", []).append({"hooks": [{"type": "command", "command": "echo mine"}]})
        (p1 / ".claude/settings.json").write_text(json.dumps(s, indent=2))
        pol = (p1 / "policy.toml").read_text().replace("min_objections = 3", "min_objections = 4", 1)
        (p1 / "policy.toml").write_text(pol)
        keep = {f: hashlib.sha256((p1 / f).read_bytes()).hexdigest()
                for f in ("formal/Formal/Main.lean", "scratch/figures/sweep.png", "RESEARCH.md")}

        before = tree_hash(p1)
        rc, out = run(tmp, U, "upgrade", p1, "--dry-run")
        expect("--dry-run lists the plan and changes nothing", rc == 0 and "nothing written" in out
               and tree_hash(p1) == before, out)

        rc, out = run(tmp, U, "upgrade", p1)
        expect("upgrade runs", rc == 0 and "upgrade: done" in out, out)
        T = p1 / "tools/research-os"
        expect("new tools arrive (state.py, env_check.py, usage.py) and SKILL_PATH points to this skill",
               all((T / x).exists() for x in ("state.py", "env_check.py", "usage.py"))
               and (T / "SKILL_PATH").read_text().strip() == str(S.parent), out)
        claude = (p1 / "CLAUDE.md").read_text()
        expect("CLAUDE.md is the new template with the user's lines kept at the end",
               "state.py start" in claude and claude.rstrip().endswith("Always use exact arithmetic."), claude[-300:])
        expect("an unedited agent file is replaced by the new one",
               (p1 / ".claude/agents/blue-team.md").read_bytes() == (tpl / ".claude/agents/blue-team.md").read_bytes())
        lib = (p1 / ".claude/agents/librarian.md").read_text()
        expect("the librarian works in batches from recorded fields, and stops on a safety check",
               "--fields --limit" in lib and "safety check" in lib and "log/LOG.md" not in lib, lib[:400])
        expect("CLAUDE.md carries the safety-stop rule and asks agents for records, not their thinking",
               "safety-stop" in claude and "research records only" in claude, claude[:600])
        expect("CLAUDE.md asks for a reason before every line of attack and has no long shot or rebuttal probe",
               "--why-it-could-work" in claude and "long shot" not in claude and "rebuttal probe" not in claude
               and "step-back" in claude, claude[:300])
        expect("plant.py and the unlock-review template arrive; the blue team checks planted errors and weakened statements",
               (T / "plant.py").exists() and (p1 / "redteam/unlock-review.md").exists()
               and "planted error" in (p1 / ".claude/agents/blue-team.md").read_text(), out)
        expect("RESEARCH.md is left alone, and the report says to add the AI-use section by hand",
               "to do by hand" in out and "AI help" in out, out)
        st = json.loads((p1 / ".claude/settings.json").read_text())
        cmds = json.dumps(st)
        expect("settings: the SessionStart hook is added; the user's permission and own hook stay",
               "SessionStart" in st["hooks"] and "state.py" in cmds and "echo mine" in cmds
               and st.get("permissions") == {"allow": ["Bash(lake build)"]}, json.dumps(st)[:500])
        expect("settings: the review-budget hook for Task/Agent arrives, and reviews.py with it",
               any(g.get("matcher") == "Task|Agent" and "reviews.py" in json.dumps(g)
                   for g in st.get("hooks", {}).get("PreToolUse", [])) and (T / "reviews.py").exists(), json.dumps(st)[:800])
        expect("settings: the backup hook after each write arrives; derivations/ and salvage/ too",
               any("backup --hook" in json.dumps(g) for g in st.get("hooks", {}).get("PostToolUse", []))
               and (p1 / "derivations/README.md").exists() and (p1 / "salvage/README.md").exists(), json.dumps(st)[:800])
        pol = tomllib.loads((p1 / "policy.toml").read_text())
        expect("policy: the [keep] backup settings are added", pol.get("keep", {}).get("backup") is True
               and pol["keep"].get("watch_all") is True, json.dumps(pol.get("keep")))
        expect("policy: the user's value stays; new keys keep the old behaviour; earlier defaults are not moved",
               pol["bets"]["min_objections"] == 4 and pol["bets"]["min_objections_rereview"] == 4
               and pol["review"]["merge_types"] == [] and pol["review"]["max_fix_rounds"] == 1
               and pol["review"]["max_reviews_between_progress"] == 4 and pol["review"]["max_review_share"] == 0.3
               and pol["bets"]["free_rounds"] == 1 and pol["knowledge"]["consolidate_every"] == 3
               and pol["goal"]["max_blocks_per_session"] == 20 and pol["knowledge"]["librarian_batch"] == 8
               and pol["goal"]["max_rounds_without_progress"] == 8 and pol["bets"]["max_probes_per_step"] == 4
               and pol["review"]["lock_statements"] is True and pol["seeds"]["required_for"] == ["theorem"],
               json.dumps(pol)[:600])
        expect("the report names the earlier defaults it left alone", "free_rounds: 1 (an earlier default) -> 2" in out, out)
        expect("Lean file, figure and RESEARCH.md are untouched",
               all(hashlib.sha256((p1 / f).read_bytes()).hexdigest() == h for f, h in keep.items()))
        arch = sorted((p1 / "archive").glob("upgrade-*"))
        expect("every changed file was copied to archive/upgrade-*/ first, with REPORT.md",
               arch and (arch[-1] / "REPORT.md").exists() and (arch[-1] / "CLAUDE.md").exists()
               and (arch[-1] / "policy.toml").exists() and (arch[-1] / "tools/research-os/bets.py").exists())
        rc, out = run(p1, T / "state.py", "start")
        expect("the upgraded project starts, and its tools match the skill",
               "tools       match the installed skill" in out and (p1 / "STATE.md").exists(), out)
        rc, out = run(tmp, U, "upgrade", p1)
        expect("a second upgrade changes nothing", "already up to date" in out, out)
        rc, out = run(tmp, U, "upgrade", p1, "--new-defaults")
        pol = tomllib.loads((p1 / "policy.toml").read_text())
        dec = (p1 / "plan/decisions.md").read_text()
        expect("--new-defaults moves the earlier defaults and the kept behaviour, and records the decision",
               pol["bets"]["free_rounds"] == 2 and pol["knowledge"]["consolidate_every"] == 6
               and pol["bets"]["min_objections_rereview"] == 1 and pol["review"]["merge_types"] == ["lemma", "computation"]
               and pol["bets"]["min_objections"] == 4 and "--new-defaults" in dec, out)

        rc, out = run(tmp, U, "upgrade", p2)
        expect("a CLAUDE.md edited in the middle is kept, and the new version is written beside it",
               "my note: rounds are short" in (p2 / "CLAUDE.md").read_text() and (p2 / "CLAUDE.md.new").exists()
               and "kept yours" in out, out)

    # ---------------- environment check
    p = tmp / "env"
    run(tmp, S / "rinit.py", "new", p, "--title", "t")
    E = p / "tools/research-os/env_check.py"
    bare = {**os.environ, "PATH": str(tmp / "nobin"), "HOME": str(tmp / "home")}
    rc, out = run(p, E, "--brief", env=bare)
    expect("nothing needed yet: no FAIL, and the missing Lean and LaTeX are named for later",
           rc == 0 and out.startswith("ok") and "Lean (lake)" in out and "LaTeX" in out, out)
    (p / "formal/F").mkdir(parents=True)
    (p / "formal/F/A.lean").write_text("theorem a : True := trivial\n")
    (p / "paper/main.tex").write_text("\\documentclass{amsart}\n")
    rc, out = run(p, E, "--brief", env=bare)
    expect("a Lean file and a .tex file make Lean and LaTeX needed now: FAIL with how to install",
           rc == 1 and "needed now: Lean (lake)" in out and "needed now: LaTeX" in out and "elan" in out, out)
    rc, out = run(p, p / "tools/research-os/state.py", "start", env=bare)
    expect("state.py start shows the environment line and counts it", "FAIL environment" in out and "checks: 7/8" in out, out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
