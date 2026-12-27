#!/usr/bin/env python3
"""Install only the research-os folder, as a user would, and check that the whole workflow runs from it.

1. Copy research-os/ alone into an empty skills folder (no other skill, no repository files next to it).
2. The copy is the only skill: one SKILL.md, every module named in it present with its GUIDE.md.
3. No pictures or sample PDFs; the size stays small.
4. Every file reference inside the copy resolves inside the copy (linkcheck.py).
5. Every Python file compiles; every script answers --help (Blender's needs Blender and is only compiled).
6. A new project made from the copy starts, records where the skill is, and finds the module guides there.
Run: python tests/install/test_install.py (no pytest needed).
"""
import py_compile, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import linkcheck  # noqa: E402

fails = 0
MAX_BYTES = 1_745_000   # 1.26 MB at the single-skill merge; Codex, adapters, locks, trials, operation figures, the D11 emphasis check, the review budget, backups, the Lean version check and induction cards since


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def run(cwd, *args, timeout=60):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


with tempfile.TemporaryDirectory() as tmp:
    skills = Path(tmp) / "home/.claude/skills"
    skills.mkdir(parents=True)
    sk = skills / "research-os"
    shutil.copytree(REPO / "research-os", sk, ignore=shutil.ignore_patterns("__pycache__"))
    expect("the skills folder holds one skill", [p.name for p in skills.iterdir()] == ["research-os"])

    # 2. one skill, all modules
    found = sorted(str(p.relative_to(sk)) for p in sk.rglob("SKILL.md"))
    expect("exactly one SKILL.md (modules use GUIDE.md, so no second skill is registered)", found == ["SKILL.md"], found)
    head = (sk / "SKILL.md").read_text().split("---")[1]
    expect("SKILL.md front matter names the skill and describes it", "name: research-os" in head and "description:" in head)
    router = (sk / "SKILL.md").read_text()
    named = set(re.findall(r"`modules/([a-z-]+)/", router)) | set(re.findall(r"^\| `([a-z-]+)`", router, re.M))
    named |= {m for line in re.findall(r"^\| (`[a-z-]+` / `[a-z-]+`(?: / `[a-z-]+`)?) \|", router, re.M)
              for m in re.findall(r"`([a-z-]+)`", line)}
    have = {p.parent.name for p in (sk / "modules").glob("*/GUIDE.md")}
    expect("every module the router names exists with a GUIDE.md", named and named <= have, sorted(named - have))
    expect("every module folder is named in the router", have <= named, sorted(have - named))
    for m in ("lean", "blueteam", "redteam", "paper", "latex", "data", "blender", "venue", "model-paper",
              "methods", "math-check"):
        expect(f"module {m} is installed", (sk / "modules" / m / "GUIDE.md").exists())

    # 3. size
    files = [p for p in sk.rglob("*") if p.is_file()]
    big = [str(p.relative_to(sk)) for p in files if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".pdf", ".gif")]
    size = sum(p.stat().st_size for p in files)
    expect("no pictures or sample PDFs in the installed skill", not big, big[:5])
    expect(f"installed size below {MAX_BYTES // 1000} kB ({size // 1000} kB, {len(files)} files)", size < MAX_BYTES)

    # 4. references
    n, bad = linkcheck.check(sk)
    expect(f"all {n} file references inside the installed skill resolve", not bad, "\n".join(bad[:10]))

    # 5. scripts
    errs = []
    for f in sk.rglob("*.py"):
        try:
            py_compile.compile(str(f), doraise=True, cfile=str(Path(tmp) / "c.pyc"))
        except py_compile.PyCompileError as e:
            errs.append(str(e))
    expect("every Python file in the installed skill compiles", not errs, "\n".join(errs[:5]))
    bad = []
    for f in sorted(sk.glob("scripts/*.py")) + sorted(sk.glob("modules/*/scripts/*.py")):
        if f.name.startswith("_") or f.name in ("scistudio.py", "guard_writes.py", "stop_gate.py"):
            # helper module; Blender-only script; hooks that read their input from stdin
            continue
        rc, out = run(tmp, f, "--help")
        if "Traceback" in out or rc not in (0, 2):
            bad.append(f"{f.relative_to(sk)} rc={rc}: {out.strip().splitlines()[-1] if out.strip() else ''}")
    expect("every script answers --help from the installed copy", not bad, "\n".join(bad))

    # 6. a project made from the installed copy
    p = Path(tmp) / "proj"
    rc, out = run(tmp, sk / "scripts/rinit.py", "new", p, "--title", "Install check")
    expect("rinit makes a project from the installed copy", rc == 0 and (p / "CLAUDE.md").exists(), out)
    sp = (p / "tools/research-os/SKILL_PATH").read_text().strip() if (p / "tools/research-os/SKILL_PATH").exists() else ""
    expect("the project records where the skill is", Path(sp) == sk, sp)
    text = "\n".join(f.read_text() for f in [p / "CLAUDE.md", *sorted((p / ".claude/agents").glob("*.md"))])
    refs = sorted(set(re.findall(r"`((?:modules|references)/[A-Za-z0-9_./-]+\.md)`", text)))
    missing = [r for r in refs if not (Path(sp) / r).exists()]
    expect(f"the {len(refs)} skill files the project's rules point to exist under SKILL_PATH", refs and not missing, missing)
    rc, out = run(p, p / "tools/research-os/state.py", "start")
    expect("state.py start runs in the new project", rc == 0 and (p / "STATE.md").exists(), out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
