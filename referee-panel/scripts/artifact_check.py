#!/usr/bin/env python3
"""Mechanical checks of how a submission's materials are laid out, for the `artifact` seat.

    artifact_check.py [--dir REVIEW_DIR]        # inside a review folder (rp.py init)
    artifact_check.py --path SUBMISSION_FOLDER  # on any folder, e.g. an author checking before submission

A referee should find every key piece in a minute and reproduce the results with one documented command.
The checks follow the artifact-evaluation practice of POPL/PLDI-style committees and ACM badges (a README
that lists the paper's claims and where each is checked, setup and a quick sanity run, pinned versions,
an archived copy), Lean practice (lean-toolchain, a committed lake-manifest.json, a theorem-to-declaration
map as in leanblueprint) and the AMS guideline that every calculation be examinable.

Each line is PASS, WARN or MISSING with where the check looked. Written to artifact_scan.md in a review
folder. This is a scan; whether the materials actually reproduce the paper is the seat's judgement after it
has run them.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rp import CODE_EXT, DATA_EXT, find_dir, load_json, panel, submission_files  # noqa: E402

README_NAMES = ("README.md", "README.txt", "README", "README.rst", "ARTIFACT.md", "REPRODUCE.md")
SECTIONS = {
    "claims": r"claim|theorem|correspond|map(ping)?|对应|定理",
    "setup": r"install|setup|set up|requirement|depend|环境|安装",
    "run": r"reproduc|run |usage|make |lake build|python |bash |复现|运行",
    "expected": r"expected|output|result|should (print|see|take)|takes? (about|~)|minutes|hours|预期|输出|耗时",
}
ENTRY = ("Makefile", "reproduce.sh", "run.sh", "run_all.sh", "justfile", "Justfile", "reproduce.py", "run_all.py",
         "Snakefile", "dvc.yaml", "noxfile.py", "tox.ini")
PIN_FILES = ("requirements.lock", "poetry.lock", "uv.lock", "Pipfile.lock", "environment.yml", "conda-lock.yml",
             "renv.lock", "Manifest.toml", "flake.lock", "Dockerfile", "package-lock.json", "Cargo.lock")
ABS_PATH = re.compile(r"(?<![\w/])(/home/|/Users/|/mnt/[a-z]/|[A-Z]:\\\\(Users|Documents))")
ARCHIVE = re.compile(r"zenodo|10\.5281/|softwareheritage|swh:1:|figshare|osf\.io|doi\.org/10\.", re.I)


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def scan(sub: Path, claims: list[dict], files: list[Path]) -> list[tuple[str, str, str]]:
    rel = {str(p.relative_to(sub)): p for p in files}
    out: list[tuple[str, str, str]] = []

    def add(status, item, detail):
        out.append((status, item, detail))

    code = [p for p in files if p.suffix in CODE_EXT]
    lean = [p for p in files if p.suffix == ".lean"]
    data = [p for p in files if p.suffix in DATA_EXT and p.suffix not in (".txt", ".json")]
    has_material = bool(code or lean or data)

    # A1 README at the top, with the four parts an evaluator looks for
    readme = next((sub / n for n in README_NAMES if (sub / n).exists()), None)
    if not readme:
        add("MISSING", "A1 top-level README", "no README.md / ARTIFACT.md at the top: a referee has no entry point")
        rtext = ""
    else:
        rtext = read(readme)
        miss = [k for k, pat in SECTIONS.items() if not re.search(pat, rtext, re.I)]
        add("PASS" if not miss else "WARN", "A1 top-level README",
            f"{readme.name}" + (f": no part on {', '.join(miss)}" if miss else ": claims, setup, run, expected output"))

    # A2 claim map: every headline claim, and every formal or computed claim, findable from one table
    maptext = rtext + "".join(read(p) for n, p in rel.items() if re.search(r"(?i)claims?\.md|blueprint|formalization", n))
    blueprint = any("\\lean{" in read(p) for p in files if p.suffix == ".tex")
    unmapped = []
    for c in claims:
        want = c.get("headline") or c.get("formal") or c.get("kind") in ("numerical", "empirical", "algorithm")
        if not want:
            continue
        keys = [c.get("label", ""), c.get("formal", "")]
        if not any(k and k.lower() in maptext.lower() for k in keys):
            unmapped.append(c["id"] + (f" ({c.get('label')})" if c.get("label") else ""))
    if claims and has_material:
        add("PASS" if not unmapped else "MISSING", "A2 claim-to-material map",
            ("every headline, formal and computed claim is named in the README/claims file"
             + (" (blueprint \\lean{} tags found)" if blueprint else "")) if not unmapped else
            f"not named in the README or a claims file: {', '.join(unmapped)}")
    elif has_material:
        row = re.search(r"(?im)^\|.*\b(theorem|thm|lemma|prop\w*|corollary|table|fig\w*|定理|引理)\b.*"
                        r"(\.lean|\.py|\.ipynb|\.jl|\.m|\.sage|\.csv)\b", maptext)
        add("PASS" if row else "WARN", "A2 claim-to-material map",
            "a table maps paper results to files" if row else
            "no table from the paper's results to the files that check them")

    # A3 one command
    entry = [n for n in ENTRY if (sub / n).exists()]
    lean_only = lean and not code
    if has_material:
        if entry or (lean_only and re.search(r"lake (build|exe)", rtext)):
            add("PASS", "A3 one documented command", ", ".join(entry) or "`lake build` in the README")
        else:
            add("MISSING", "A3 one documented command", "no Makefile / reproduce.sh / run_all script at the top")

    # A4 versions pinned
    if lean:
        roots = {p.parent for p in files if p.name in ("lakefile.lean", "lakefile.toml")}
        tc = [p for p in files if p.name == "lean-toolchain"]
        man = [p for p in files if p.name == "lake-manifest.json"]
        if not tc:
            add("MISSING", "A4 Lean toolchain pinned", "no lean-toolchain file: the Lean version is unknown")
        else:
            v = read(tc[0]).strip()
            bad = re.search(r"rc|nightly|master", v)
            add("WARN" if bad else "PASS", "A4 Lean toolchain pinned",
                f"{tc[0].relative_to(sub)}: {v}" + (" (a release candidate or nightly, not a stable release)" if bad else ""))
        add("PASS" if man else "MISSING", "A4 Mathlib and dependencies pinned",
            "lake-manifest.json committed" if man else "no lake-manifest.json: dependency revisions are not pinned")
        if not roots:
            add("MISSING", "A4 Lean project file", "no lakefile.lean / lakefile.toml: the formal files cannot be built as a project")
    if code:
        pins = [n for n in rel if Path(n).name in PIN_FILES]
        reqs = [p for p in files if p.name in ("requirements.txt", "pyproject.toml")]
        loose = [p for p in reqs if p.name == "requirements.txt" and
                 any(ln.strip() and not ln.startswith("#") and "==" not in ln for ln in read(p).splitlines())]
        if pins:
            add("PASS", "A4 code dependencies pinned", ", ".join(pins[:3]))
        elif reqs and not loose:
            add("PASS", "A4 code dependencies pinned", ", ".join(p.name for p in reqs))
        elif reqs:
            add("WARN", "A4 code dependencies pinned", f"{loose[0].relative_to(sub)} has versions without ==")
        else:
            add("MISSING", "A4 code dependencies pinned", "no requirements / lock file / environment file")

    # A5 portability: no machine-specific absolute paths
    absp = []
    for p in code + [p for p in files if p.suffix in (".sh", ".toml", ".yml", ".yaml", ".cfg")]:
        for i, ln in enumerate(read(p).splitlines(), 1):
            if ABS_PATH.search(ln):
                absp.append(f"{p.relative_to(sub)}:{i}")
    if code:
        add("PASS" if not absp else "MISSING", "A5 no machine-specific paths",
            "none" if not absp else "absolute paths: " + ", ".join(absp[:5]))

    # A6 formal files in one project, not scattered
    if lean:
        dirs = sorted({str(p.parent.relative_to(sub)) for p in lean})
        tops = {d.split("/")[0] for d in dirs}
        add("PASS" if len(tops) <= 1 else "WARN", "A6 formal files in one place",
            f"{len(lean)} .lean files under {', '.join(sorted(tops))}" +
            ("" if len(tops) <= 1 else ": spread over several top-level folders"))

    # A7 data and outputs
    if code:
        res = [n for n in rel if re.match(r"(?i)(results?|outputs?|expected)/", n)]
        add("PASS" if res else "WARN", "A7 expected outputs included",
            f"{len(res)} files under results/ or outputs/" if res else
            "no results/ or expected outputs to compare a rerun against")
        big = [n for n, p in rel.items() if p.stat().st_size > 50_000_000]
        if big:
            add("WARN", "A7 large files", f"over 50 MB: {', '.join(big[:3])}; archive them and give a download script with checksums")

    # A8 licence and archive
    if has_material:
        lic = any(Path(n).name.upper().startswith(("LICENSE", "LICENCE", "COPYING")) for n in rel)
        add("PASS" if lic else "WARN", "A8 licence", "LICENSE file" if lic else "no licence: others may not reuse the code")
        alltext = rtext + "".join(read(p) for p in files if p.suffix in (".tex", ".md", ".cff"))
        add("PASS" if ARCHIVE.search(alltext) else "WARN", "A8 archived copy",
            "archive DOI or Software Heritage id found" if ARCHIVE.search(alltext) else
            "no Zenodo / Software Heritage / DOI for the materials: a link to a mutable repository only")

    # A9 soundness commands for formal proofs
    if lean:
        say = re.search(r"#print axioms|sorry|axiom", rtext, re.I)
        add("PASS" if say else "WARN", "A9 proof soundness check documented",
            "README says how to check for sorry/axioms" if say else
            "README does not say how to check that no sorry or extra axiom carries the proof (#print axioms)")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir")
    ap.add_argument("--path")
    a = ap.parse_args()
    if a.path:
        sub, d, claims = Path(a.path).resolve(), None, []
        files = submission_files(sub, None)
    else:
        d = find_dir(Path(a.dir or ".").resolve())
        sub = Path(panel(d)["panel"]["submission"])
        claims = load_json(d / "claims.json", {"claims": []})["claims"]
        files = submission_files(sub, d)
    res = scan(sub, claims, files)
    lines = ["Materials scan (artifact_check.py):", ""] + [f"- {s:<7} {item}: {det}" for s, item, det in res]
    n_miss = sum(s == "MISSING" for s, _, _ in res)
    lines += ["", f"{n_miss} missing, {sum(s == 'WARN' for s, _, _ in res)} warnings, "
              f"{sum(s == 'PASS' for s, _, _ in res)} passed"]
    text = "\n".join(lines) + "\n"
    if d:
        (d / "artifact_scan.md").write_text(text, encoding="utf-8")
    print(text, end="")
    _ = json


if __name__ == "__main__":
    main()
