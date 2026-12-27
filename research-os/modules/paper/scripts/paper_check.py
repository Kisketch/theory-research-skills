#!/usr/bin/env python3
"""Run every check on a paper with one command, and print only what needs attention.

    python paper_check.py paper/main.tex                 # finds the PDF, design.toml, symbols.toml, figures and the
                                                         # research-os project around it by itself
    python paper_check.py paper/main.tex --draft         # while writing: source checks only (no PDF, references, claims)
    python paper_check.py paper/main.tex --family math-journal     # also the house style of the venue
    python paper_check.py paper/main.tex --package dist/paper.tar.gz     # also the archive you will submit
    python paper_check.py paper/main.tex --only layout,language --max 0  # some checks, every finding

Checks (each is a script that can also be run alone; its --help lists its rules):
    layout texlint --layout      language proselint         reasoning intro_audit       figures figure_plan
    design design_audit          labels figure_text_check   symbols symbol_map check    references ref_audit
    claims paper_claims          venue style_match          pdf pdf_audit               package package_check

Each check's full output goes to <paper folder>/checks/<name>.txt. A check that could not run is listed with the
reason: it is not a pass. Exit code 0: every check that applies ran and is clean; 1: findings; 2: nothing found but
a check that applies could not run. Read each finding before acting: fix it, or keep it with a one-line reason.
Standard library only (some checks need their own libraries and say so).
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULES = HERE.parents[1]
FINDING = re.compile(r"\[[A-Z]{1,3}\d+[a-z]?\b[^\]]*\] (?!\(note\))|: \[[a-z][a-z-]+\]|^\s*(CHECK|FLAG|ERROR|FAIL)\b|"
                     r"^\s*[A-Z]{1,2}\d+[a-z]? \S")
MISSING = re.compile(r"No module named '([\w.]+)'|needs? (PyMuPDF)|(\w+) not installed", re.I)


def find_project(start: Path):
    return next((d for d in (start, *start.parents) if (d / "RESEARCH.md").exists()), None)


def first(*paths):
    return next((p for p in paths if p and p.exists()), None)


def plan(a):
    """[(name, command or None, why it does not run, applies)]"""
    tex, d = a.tex, a.tex.parent
    pdf = a.pdf or first(tex.with_suffix(".pdf"))
    brief, symbols = first(d / "design.toml"), first(d / "symbols.toml", d / "figures/symbols.toml")
    figs = sorted({*d.glob("figures/*.pdf"), *d.glob("fig*.pdf")})
    labels = sorted({*d.glob("figures/*.labels.json"), *d.glob("*.labels.json")})
    proj = find_project(d)
    claims = first(proj / "tools/research-os/paper_claims.py") if proj else None
    records = first(d / "refs-verified.json")
    py, L = sys.executable, MODULES / "latex/scripts"
    body = tex.read_text(encoding="utf-8", errors="replace")
    out = [("layout", [py, L / "texlint.py", "--layout", tex], "", True),
           ("language", [py, L / "proselint.py", tex], "", True),
           ("reasoning", [py, HERE / "intro_audit.py", tex], "", True),
           ("figures", [py, HERE / "figure_plan.py", tex], "", True),
           ("design", [py, HERE / "design_audit.py", *(["--brief", brief] if brief else []), "--tex", tex,
                       *(["--paper", pdf] if pdf and not a.draft else []), *(["--figures", *figs] if figs else [])],
            "", True),
           ("labels", [py, HERE / "figure_text_check.py", tex, "--labels", *labels] if labels else None,
            "" if labels else "no figures/*.labels.json (figstyle.save writes them)", bool(labels)),
           ("symbols", [py, HERE / "symbol_map.py", "check", symbols, tex] if symbols else None,
            "" if symbols else "no symbols.toml: draw a symbol map if the paper has about ten or more named quantities",
            bool(symbols))]
    if not a.draft:
        out += [("references", [py, HERE / "ref_audit.py", "check", tex, *(["--project", proj] if proj else [])], "", True),
                ("claims", [py, claims, tex] if claims else None, "" if claims else "not in a research-os project", bool(claims)),
                ("pdf", [py, HERE / "pdf_audit.py", "check", pdf, *(["--records", records] if records else [])]
                 if pdf else None, "" if pdf else f"no {tex.stem}.pdf: compile the paper first", True)]
    if a.family:
        out.append(("venue", [py, MODULES / "venue/scripts/style_match.py", tex, "--family", a.family,
                              *(["--pdf", pdf] if pdf else [])], "", True))
    if a.package:
        out.append(("package", [py, HERE / "package_check.py", a.package, "--build"], "", True))
    if not brief:
        out = [(n, c, w, ap) if n != "design" else (n, c, "default limits: no design.toml next to the paper", ap)
               for n, c, w, ap in out]
    return out, "\\begin{document}" in body


def run(job, outdir):
    name, cmd, why, applies = job
    if cmd is None:
        return name, "skipped", 0, [], why, applies
    r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
    text = r.stdout + r.stderr
    (outdir / f"{name}.txt").write_text("$ " + " ".join(str(x) for x in cmd[1:]) + "\n\n" + text, encoding="utf-8")
    finds = [ln.strip() for ln in text.splitlines() if FINDING.search(ln)]
    broken = MISSING.search(text)
    if broken:
        lib = next(g for g in broken.groups() if g)
        if "Traceback" in text or not finds:
            return name, "not run", 0, [], f"{lib} is not installed" + ("" if "Traceback" in text else
                                                                       "; the parts that need it did not run"), applies
        why = f"{lib} is not installed, so this check is incomplete"
    if "Traceback" in text or r.returncode not in (0, 1):
        return name, "not run", 0, [], (text.strip().splitlines() or ["no output"])[-1][:160], applies
    if r.returncode == 0:
        return name, "clean", 0, [], why, applies
    return name, "findings", len(finds) or 1, finds or text.strip().splitlines()[-3:], why, applies


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex", type=Path)
    ap.add_argument("--pdf", type=Path, help="default: the .tex file's name with .pdf")
    ap.add_argument("--draft", action="store_true", help="source checks only")
    ap.add_argument("--family", help="venue family for style_match.py: math-journal, tcs-conference, ml-conference")
    ap.add_argument("--package", type=Path, help="the submission archive, checked with --build")
    ap.add_argument("--only", help="comma-separated check names")
    ap.add_argument("--max", type=int, default=6, help="findings printed per check (0: all)")
    a = ap.parse_args(argv)
    a.tex = a.tex.resolve()
    if not a.tex.is_file():
        sys.exit(f"paper_check: {a.tex} not found")
    jobs, is_main = plan(a)
    if not is_main:
        print(f"note: {a.tex.name} has no \\begin{{document}}: give the paper's main .tex file")
    if a.only:
        want = {x.strip() for x in a.only.split(",")}
        unknown = want - {j[0] for j in jobs}
        if unknown:
            sys.exit(f"paper_check: no check named {', '.join(sorted(unknown))} here")
        jobs = [j for j in jobs if j[0] in want]
    outdir = a.tex.parent / "checks"
    outdir.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(lambda j: run(j, outdir), jobs))
    for name, st, n, finds, why, _ in res:
        print(f"{name:11s} " + {"clean": "ok", "findings": f"{n} finding(s)", "skipped": "skipped",
                                "not run": "NOT RUN"}[st] + (f" ({why})" if why else ""))
        shown = finds if a.max == 0 else finds[:a.max]
        for f in shown:
            print("    " + f.replace(str(a.tex.parent) + "/", "")[:240])
        if len(finds) > len(shown):
            print(f"    ... {len(finds) - len(shown)} more in checks/{name}.txt")
    bad = sum(1 for r in res if r[1] == "findings")
    stuck = [r[0] for r in res if r[1] == "not run" or r[1] == "skipped" and r[5]]
    print(f"paper_check: {sum(r[2] for r in res)} finding(s) in {bad} check(s)"
          + (f"; could not run: {', '.join(stuck)}" if stuck else "") + f"; full output in {outdir.name}/")
    return 1 if bad else 2 if stuck else 0


if __name__ == "__main__":
    sys.exit(main())
