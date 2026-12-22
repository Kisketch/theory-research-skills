"""Find file references inside the installable skill that do not resolve inside it.

A reference is a path in backticks or a Markdown link that names a file or folder of the skill
(`references/...`, `scripts/...`, `modules/...`, `templates/...`, `../...`, `<this skill>/...`).
Paths inside a research project (`results/`, `log/`, `tools/research-os/`, ...) are not references to
the skill and are ignored. Usage: python linkcheck.py [SKILL_DIR]   (exit 1 if anything is unresolved)
"""
import re, sys, posixpath
from pathlib import Path

SKILL_ROOTS = ("references/", "scripts/", "modules/", "templates/", "styles/", "data/", "examples/", "GUIDE.md", "SKILL.md")
REPO_ONLY = ("extras/", "tests/")
PROJECT = ("data/raw", "data/derived", "data/PROVENANCE", "data/sheet")
TOKEN = re.compile(r"`([^`\s]+)`|\]\(([^)\s]+)\)")


def candidates(tok, f, skill):
    rel = f.parent
    mod = None
    parts = f.relative_to(skill).parts
    if parts[0] == "modules" and len(parts) > 2:
        mod = skill / "modules" / parts[1]
    if tok.startswith("<this skill>/"):
        return [skill / tok[len("<this skill>/"):]]
    if tok.startswith("../") or tok.startswith("./"):
        return [Path(posixpath.normpath(str(rel / tok)))]
    if "/" not in tok:
        return None            # a bare file name in prose ("each module's GUIDE.md")
    if tok.startswith(SKILL_ROOTS):
        c = [rel / tok]
        if mod: c.append(mod / tok)
        c.append(skill / tok)
        return c
    return None


def check(skill):
    skill = Path(skill).resolve()
    bad, n = [], 0
    for f in sorted(skill.rglob("*")):
        if not f.is_file() or f.suffix not in (".md", ".py", ".toml", ".tex"):
            continue
        for ln, line in enumerate(f.read_text(errors="ignore").splitlines(), 1):
            for m in TOKEN.finditer(line):
                tok = (m.group(1) or m.group(2)).rstrip(".,;:")
                tok = tok.split("#")[0]
                if not tok or tok.startswith(("http", "mailto")) or "*" in tok or "{" in tok or "<" in tok[1:] and not tok.startswith("<this skill>"):
                    continue
                if tok.startswith(REPO_ONLY):
                    continue           # in the repository, not in the installed skill (said so in the text)
                if "…" in tok or tok.startswith(PROJECT) or tok.endswith("HANDBOOK.md"):
                    continue           # a path inside a research project, not in the skill
                c = candidates(tok, f, skill)
                if c is None:
                    continue
                n += 1
                if not any(p.exists() for p in c):
                    bad.append(f"{f.relative_to(skill)}:{ln}: {tok}")
    return n, bad


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "research-os"
    n, bad = check(root)
    for b in bad:
        print("UNRESOLVED", b)
    print(f"{n} references checked, {len(bad)} unresolved")
    sys.exit(1 if bad else 0)
